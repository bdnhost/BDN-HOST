import csv
import io
import logging
import pandas as pd
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import current_app

from app import db
from models import Lead, PhoneNumber, LeadTag, Campaign, CampaignRecipient, Message
from services.llm_service import LLMService

logger = logging.getLogger(__name__)

class LeadImportService:
    def __init__(self):
        self.llm_service = LLMService()
    
    def process_file(self, file, business_category=None, campaign_id=None, 
                     auto_analyze=True, skip_existing=True):
        """
        Process uploaded file containing lead information
        
        Args:
            file: The uploaded file object
            business_category: Default business category for leads
            campaign_id: Optional campaign ID to add leads to
            auto_analyze: Whether to run AI analysis on leads
            skip_existing: Whether to skip existing phone numbers
            
        Returns:
            dict: Summary of import results
        """
        filename = secure_filename(file.filename)
        extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        
        try:
            # Process based on file type
            if extension == 'csv':
                try:
                    # Try standard CSV reading first
                    df = pd.read_csv(file)
                except Exception as csv_error:
                    # If failed, try with more flexible CSV parsing options
                    logger.info(f"Standard CSV parsing failed, trying with flexible options: {str(csv_error)}")
                    file.seek(0)  # Reset file pointer
                    try:
                        # Try with quotechar to handle fields with commas
                        df = pd.read_csv(
                            file,
                            quotechar='"',  # Use double-quote as quote character
                            escapechar='\\',  # Use backslash as escape character
                            on_bad_lines='skip'  # Skip problematic lines
                        )
                    except Exception as flexible_csv_error:
                        # If still failing, try reading with different delimiter detection
                        logger.info(f"Flexible CSV parsing failed, trying with delimiter detection: {str(flexible_csv_error)}")
                        file.seek(0)  # Reset file pointer
                        try:
                            # Read as plain text to detect the delimiter
                            raw_data = file.read().decode('utf-8', errors='replace')
                            # Check for semicolon delimiter (common in some regions)
                            if ';' in raw_data.split('\n')[0]:
                                delimiter = ';'
                            else:
                                delimiter = ','
                            
                            # Try again with detected delimiter
                            df = pd.read_csv(
                                io.StringIO(raw_data),
                                delimiter=delimiter,
                                quotechar='"',
                                escapechar='\\',
                                on_bad_lines='skip'
                            )
                        except Exception as final_error:
                            return {'success': False, 'message': 'יש בעיה בפורמט הקובץ. וודא שאין פסיקים בתוך השדות או שהשדות עם פסיקים נמצאים בתוך גרשיים. רקע: ' + str(final_error)}
            elif extension in ['xlsx', 'xls']:
                df = pd.read_excel(file)
            else:
                return {'success': False, 'message': 'פורמט קובץ לא נתמך. יש להעלות קובץ CSV או Excel בלבד.'}
            
            return self.process_dataframe(df, business_category, campaign_id, auto_analyze, skip_existing)
            
        except Exception as e:
            logger.error(f"Error processing lead import file: {str(e)}")
            return {'success': False, 'message': f'שגיאה בעיבוד הקובץ: {str(e)}'}
    
    def process_dataframe(self, df, business_category=None, campaign_id=None, 
                         auto_analyze=True, skip_existing=True):
        """
        Process a dataframe of lead data.
        This method handles the actual data processing and database operations.
        
        Args:
            df: pandas DataFrame containing lead data
            business_category: default business category for all leads
            campaign_id: optional campaign to add leads to
            auto_analyze: whether to analyze leads automatically
            skip_existing: whether to skip existing leads
            
        Returns:
            dict: Results of the import operation
        """
        try:
            # צ'ק לעמודת מספר טלפון בשמות שונים אפשריים
            phone_column = None
            possible_phone_columns = ['phone_number', 'phone', 'mobile', 'cell', 'telephone', 'tel', 'מספר טלפון', 'טלפון', 'נייד']
            
            for col in possible_phone_columns:
                if col in df.columns:
                    phone_column = col
                    # שינוי שם העמודה ל-phone_number לשימוש בקוד הקיים
                    df.rename(columns={col: 'phone_number'}, inplace=True)
                    break
            
            # אם לא נמצאה עמודת טלפון
            if phone_column is None:
                # ניסיון לזהות עמודת טלפון לפי תוכן
                for col in df.columns:
                    sample = df[col].astype(str)
                    if sample.str.contains(r'^\+?[0-9\-\(\) ]{8,}$', regex=True).any():
                        df.rename(columns={col: 'phone_number'}, inplace=True)
                        phone_column = col
                        break
            
            # עדיין לא נמצאה עמודת טלפון
            if not 'phone_number' in df.columns:
                return {'success': False, 'message': 'הקובץ חייב להכיל עמודה עם מספרי טלפון. נסה לשנות את שם העמודה ל-phone_number'}
            
            # Initialize counters for summary
            total_rows = len(df)
            imported_count = 0
            skipped_count = 0
            added_to_campaign = 0
            error_count = 0
            errors = []
            
            # Clean and normalize data
            df = self._clean_dataframe(df)
            
            # Get campaign if specified
            campaign = None
            if campaign_id:
                campaign = Campaign.query.get(campaign_id)
                if not campaign:
                    return {'success': False, 'message': f'קמפיין עם מזהה {campaign_id} לא נמצא'}
            
            # Process each lead
            for index, row in df.iterrows():
                try:
                    phone_number = row['phone_number']
                    
                    # Skip if empty phone number
                    if not phone_number:
                        skipped_count += 1
                        errors.append(f"שורה {index+2}: מספר טלפון ריק")
                        continue
                    
                    # Use a nested transaction for each row to prevent errors from affecting the entire batch
                    try:
                        # Check if phone number already exists and handle according to skip_existing setting
                        existing_phone = PhoneNumber.query.filter_by(number=phone_number).first()
                        existing_lead = None
                        
                        if existing_phone:
                            existing_lead = Lead.query.filter_by(phone_number_id=existing_phone.id).first()
                            
                            if skip_existing and existing_lead:
                                skipped_count += 1
                                continue
                        
                        # Create or update the lead
                        # Use phone number as default name if name is empty
                        default_name = f"ליד {phone_number}" if not row.get('name') else row.get('name')
                        
                        lead_data = {
                            'name': default_name,
                            'email': row.get('email', ''),
                            'source': row.get('source', 'import'),
                            'notes': row.get('notes', ''),
                            'business_category': row.get('business_category', business_category or 'general')
                        }
                        
                        if existing_lead:
                            # Update existing lead
                            for key, value in lead_data.items():
                                if value:  # Only update if the new value is not empty
                                    setattr(existing_lead, key, value)
                            lead = existing_lead
                        else:
                            # Create new lead with phone number
                            if not existing_phone:
                                phone = PhoneNumber(number=phone_number)
                                db.session.add(phone)
                                db.session.flush()  # Get ID without committing
                                lead_data['phone_number_id'] = phone.id
                            else:
                                lead_data['phone_number_id'] = existing_phone.id
                            
                            lead = Lead(**lead_data)
                            db.session.add(lead)
                            db.session.flush()  # Get ID without committing
                        
                        # Process tags if present
                        if 'tags' in row and row['tags']:
                            tags = [tag.strip() for tag in str(row['tags']).split(',') if tag.strip()]
                            for tag_name in tags:
                                # Check if this tag is already associated with the lead
                                existing_tag = LeadTag.query.filter_by(lead_id=lead.id, name=tag_name).first()
                                if not existing_tag:
                                    tag = LeadTag(lead_id=lead.id, name=tag_name)
                                    db.session.add(tag)
                        
                        # Add to campaign if specified
                        if campaign:
                            # Check if already in campaign
                            existing_recipient = CampaignRecipient.query.filter_by(
                                campaign_id=campaign.id, lead_id=lead.id).first()
                            
                            if not existing_recipient:
                                # Get phone_number_id from lead or related PhoneNumber
                                phone_number_id = lead.phone_number_id
                                if not phone_number_id and lead.phone_number:
                                    phone_number_id = lead.phone_number.id
                                    
                                recipient = CampaignRecipient(
                                    campaign_id=campaign.id,
                                    lead_id=lead.id,
                                    phone_number_id=phone_number_id,  # Added required phone_number_id
                                    status='pending'
                                )
                                db.session.add(recipient)
                                added_to_campaign += 1
                        
                        # Commit this record as soon as it's processed to prevent transaction issues
                        db.session.commit()
                        
                        imported_count += 1
                        
                        # Auto-analyze lead if requested and lead has a phone number with messages
                        if auto_analyze and existing_phone:
                            # Run this in background/async way in production
                            self._analyze_lead(lead)
                            
                    except Exception as row_error:
                        # Roll back the transaction for this row only
                        db.session.rollback()
                        # Re-raise to be caught by the outer try-except
                        raise row_error
                    
                except Exception as e:
                    error_count += 1
                    errors.append(f"שורה {index+2}: {str(e)}")
                    logger.error(f"Error processing lead at row {index+2}: {str(e)}")
                    # No need for rollback here, as it's already done in the inner exception handler
            
            # Commit all changes at once
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                return {'success': False, 'message': f'שגיאת מסד נתונים: {str(e)}'}
            
            # Return summary
            return {
                'success': True,
                'total_rows': total_rows,
                'imported': imported_count,
                'skipped': skipped_count,
                'added_to_campaign': added_to_campaign,
                'errors': error_count,
                'error_details': errors[:10],  # Return first 10 errors
                'has_more_errors': len(errors) > 10
            }
        except Exception as e:
            logger.error(f"Error in process_dataframe: {str(e)}")
            return {'success': False, 'message': f'שגיאה בעיבוד הנתונים: {str(e)}'}
    
    def _clean_dataframe(self, df):
        """
        Clean and normalize the DataFrame
        
        Args:
            df: DataFrame to clean
            
        Returns:
            DataFrame: Cleaned DataFrame
        """
        # Log column headers for debugging
        logger.info(f"CSV file columns: {list(df.columns)}")
        
        # Fill NaN values with empty strings
        df = df.fillna('')
        
        # Fix column names - convert to lowercase and strip whitespace
        df.columns = [col.lower().strip() for col in df.columns]
        
        # Log normalized column headers
        logger.info(f"Normalized CSV columns: {list(df.columns)}")
        
        # Check if name column exists, if not try to find alternatives
        if 'name' not in df.columns:
            # Try to find alternative columns that might contain name
            name_alternatives = ['fullname', 'full name', 'full_name', 'contact name', 'contactname', 'contact_name', 'שם']
            for alt in name_alternatives:
                if alt in df.columns:
                    logger.info(f"Using alternative column '{alt}' for name")
                    df['name'] = df[alt]
                    break
        
        # Ensure phone numbers are strings and normalized
        df['phone_number'] = df['phone_number'].astype(str)
        df['phone_number'] = df['phone_number'].apply(self._normalize_phone_number)
        
        return df
    
    def _normalize_phone_number(self, phone):
        """
        Normalize phone number format
        
        Args:
            phone: Phone number to normalize
            
        Returns:
            str: Normalized phone number
        """
        phone = str(phone).strip()
        
        # Remove common separators
        phone = phone.replace('-', '').replace(' ', '').replace('(', '').replace(')', '')
        
        # Ensure Israeli format
        if phone.startswith('+972'):
            phone = '0' + phone[4:]  # Convert +972 to 0
        elif phone.startswith('972'):
            phone = '0' + phone[3:]  # Convert 972 to 0
        
        return phone
    
    def _analyze_lead(self, lead):
        """
        Analyze a lead using AI based on their message history
        
        Args:
            lead: Lead object to analyze
        """
        try:
            # Get message history for this lead's phone number
            messages = Message.query.filter_by(sender_id=lead.phone_number_id).order_by(Message.sent_at.desc()).limit(10).all()
            
            if not messages:
                return  # No messages to analyze
            
            # Compile message content for analysis
            message_texts = [f"{'Inbound' if msg.direction == 'inbound' else 'Outbound'}: {msg.content}" 
                           for msg in messages]
            message_history = "\n".join(message_texts)
            
            # Analyze with LLM
            analysis = self.llm_service.analyze_lead_from_history(message_history)
            
            # Update lead with analysis results
            if analysis and 'business_category' in analysis:
                lead.business_category = analysis['business_category']
                db.session.commit()
        
        except Exception as e:
            logger.error(f"Error analyzing lead {lead.id}: {str(e)}")
