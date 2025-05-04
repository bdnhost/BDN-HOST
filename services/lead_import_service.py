import csv
import io
import logging
import pandas as pd
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import current_app

from app import db
from models import Lead, PhoneNumber, LeadTag, Campaign, CampaignRecipient
from services.lead_service import LeadService
from services.llm_service import LLMService
from services.message_service import MessageService

logger = logging.getLogger(__name__)

class LeadImportService:
    def __init__(self):
        self.lead_service = LeadService()
        self.llm_service = LLMService()
        self.message_service = MessageService()
    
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
                df = pd.read_csv(file)
            elif extension in ['xlsx', 'xls']:
                df = pd.read_excel(file)
            else:
                return {'success': False, 'message': 'Unsupported file format. Please upload CSV or Excel file.'}
            
            return self.process_dataframe(df, business_category, campaign_id, auto_analyze, skip_existing)
            
        except Exception as e:
            logger.error(f"Error processing lead import file: {str(e)}")
            return {'success': False, 'message': f'Error processing file: {str(e)}'}
    
    def process_dataframe(self, df, business_category=None, campaign_id=None, 
                         auto_analyze=True, skip_existing=True):
        """
        Process a pandas DataFrame of lead information
        
        Args:
            df: DataFrame with lead information
            business_category: Default business category for leads
            campaign_id: Optional campaign ID to add leads to
            auto_analyze: Whether to run AI analysis on leads
            skip_existing: Whether to skip existing phone numbers
            
        Returns:
            dict: Summary of import results
        """
        # Check if required columns exist
        if 'phone_number' not in df.columns:
            return {'success': False, 'message': 'The file must contain a "phone_number" column'}
        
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
                return {'success': False, 'message': f'Campaign with ID {campaign_id} not found'}
        
        # Process each lead
        for index, row in df.iterrows():
            try:
                phone_number = row['phone_number']
                
                # Skip if empty phone number
                if not phone_number:
                    skipped_count += 1
                    errors.append(f"Row {index+2}: Empty phone number")
                    continue
                
                # Check if phone number already exists and handle according to skip_existing setting
                existing_phone = PhoneNumber.query.filter_by(number=phone_number).first()
                existing_lead = None
                
                if existing_phone:
                    existing_lead = Lead.query.filter_by(phone_number_id=existing_phone.id).first()
                    
                    if skip_existing and existing_lead:
                        skipped_count += 1
                        continue
                
                # Create or update the lead
                lead_data = {
                    'name': row.get('name', ''),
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
                        recipient = CampaignRecipient(
                            campaign_id=campaign.id,
                            lead_id=lead.id,
                            status='pending'
                        )
                        db.session.add(recipient)
                        added_to_campaign += 1
                
                imported_count += 1
                
                # Auto-analyze lead if requested and lead has a phone number with messages
                if auto_analyze and existing_phone:
                    # Run this in background/async way in production
                    self._analyze_lead(lead)
                
            except Exception as e:
                error_count += 1
                errors.append(f"Row {index+2}: {str(e)}")
                logger.error(f"Error processing lead at row {index+2}: {str(e)}")
        
        # Commit all changes at once
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': f'Database error: {str(e)}'}
        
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
    
    def _clean_dataframe(self, df):
        """
        Clean and normalize the DataFrame
        
        Args:
            df: DataFrame to clean
            
        Returns:
            DataFrame: Cleaned DataFrame
        """
        # Fill NaN values with empty strings
        df = df.fillna('')
        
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
            messages = self.message_service.get_messages_by_phone_number_id(lead.phone_number_id, limit=10)
            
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
