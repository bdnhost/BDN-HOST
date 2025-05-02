import json
import logging
import pandas as pd
from io import StringIO
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from app import db
from models import PhoneNumber, Lead, LeadStatus


logger = logging.getLogger(__name__)


def normalize_phone_number(phone_number):
    """
    Normalize a phone number to a standard format.
    
    Args:
        phone_number (str): The phone number to normalize
        
    Returns:
        str: The normalized phone number
    """
    if phone_number is None:
        return None
        
    # Convert to string in case it's a number
    phone = str(phone_number).strip()
    
    # Remove common separators and spaces
    phone = ''.join(c for c in phone if c.isdigit() or c == '+')
    
    # Handle Israeli numbers
    if phone.startswith('972'):
        # Remove country code and add zero
        phone = '0' + phone[3:]
    elif phone.startswith('+972'):
        # Remove country code and add zero
        phone = '0' + phone[4:]
    elif len(phone) == 9 and phone.startswith('5'):
        # It's likely an Israeli mobile without the leading zero
        phone = '0' + phone
    
    return phone


def import_leads_from_csv(file_content, business_category=None):
    """
    Import leads from a CSV file.
    The file must at least have a column with phone numbers.
    
    Args:
        file_content (str): The content of the CSV file
        business_category (str, optional): Default business category for imported leads
        
    Returns:
        dict: A summary of the import operation
    """
    try:
        # Parse the CSV content
        df = pd.read_csv(StringIO(file_content))
        return import_leads_from_dataframe(df, business_category)
    except Exception as e:
        logger.error(f"Error importing leads from CSV: {str(e)}", exc_info=True)
        return {
            'status': 'error',
            'message': f"Error importing leads: {str(e)}",
            'imported': 0,
            'errors': 1,
            'skipped': 0
        }


def import_leads_from_json(file_content, business_category=None):
    """
    Import leads from a JSON file.
    The JSON should be an array of objects, each representing a lead.
    Each lead object must at least have a phone_number field.
    
    Args:
        file_content (str): The content of the JSON file
        business_category (str, optional): Default business category for imported leads
        
    Returns:
        dict: A summary of the import operation
    """
    try:
        # Parse the JSON content
        data = json.loads(file_content)
        
        # Convert JSON to DataFrame for consistent processing
        if isinstance(data, list):
            df = pd.DataFrame(data)
        else:
            # If it's a single object, wrap it in a list
            df = pd.DataFrame([data])
        
        return import_leads_from_dataframe(df, business_category)
    except Exception as e:
        logger.error(f"Error importing leads from JSON: {str(e)}", exc_info=True)
        return {
            'status': 'error',
            'message': f"Error importing leads: {str(e)}",
            'imported': 0,
            'errors': 1,
            'skipped': 0
        }


def import_leads_from_dataframe(df, business_category=None):
    """
    Import leads from a pandas DataFrame.
    
    Args:
        df (DataFrame): The pandas DataFrame containing lead data
        business_category (str, optional): Default business category for imported leads
        
    Returns:
        dict: A summary of the import operation
    """
    results = {
        'imported': 0,
        'errors': 0,
        'skipped': 0,
        'details': []
    }
    
    # Check if there's a phone number column
    phone_column = None
    possible_phone_columns = ['phone_number', 'phone', 'mobile', 'cell', 'telephone', 'tel', 'מספר טלפון', 'טלפון', 'נייד']
    
    for col in possible_phone_columns:
        if col in df.columns:
            phone_column = col
            break
    
    # If no phone column is found, try to infer it
    if phone_column is None:
        for col in df.columns:
            # Check a few rows to see if they contain phone-like data
            sample = df[col].head(5).astype(str)
            if sample.str.contains(r'\d{8,}').any():
                phone_column = col
                break
    
    if phone_column is None:
        return {
            'status': 'error',
            'message': "No phone number column found in the data",
            'imported': 0,
            'errors': 1,
            'skipped': 0
        }
    
    # Map common column names to our model fields
    column_mapping = {
        'name': ['name', 'full_name', 'customer_name', 'lead_name', 'contact_name', 'שם', 'שם מלא', 'שם לקוח', 'שם ליד'],
        'email': ['email', 'email_address', 'mail', 'דואל', 'דוא"ל', 'אימייל'],
        'notes': ['notes', 'comments', 'description', 'הערות', 'תיאור'],
        'interest_level': ['interest_level', 'interest', 'priority', 'רמת עניין', 'עדיפות'],
        'status': ['status', 'lead_status', 'סטטוס'],
        'business_category': ['business_category', 'category', 'type', 'קטגוריה', 'סוג', 'תחום']
    }
    
    # Create a dictionary to map input column names to our model fields
    field_map = {}
    for field, possible_names in column_mapping.items():
        for col_name in possible_names:
            if col_name in df.columns:
                field_map[field] = col_name
                break
    
    # Process each row
    for _, row in df.iterrows():
        try:
            # Get and normalize the phone number (required field)
            raw_phone = row[phone_column]
            phone_number = normalize_phone_number(raw_phone)
            
            if not phone_number or len(phone_number) < 8:  # Basic validation
                results['skipped'] += 1
                results['details'].append({
                    'status': 'skipped',
                    'reason': f"Invalid phone number: {raw_phone}"
                })
                continue
            
            # Check if phone number already exists
            existing_phone = PhoneNumber.query.filter_by(number=phone_number).first()
            if existing_phone:
                # Check if a lead already exists for this phone number
                existing_lead = Lead.query.filter_by(phone_number_id=existing_phone.id).first()
                if existing_lead:
                    results['skipped'] += 1
                    results['details'].append({
                        'status': 'skipped',
                        'reason': f"Lead already exists for phone number: {phone_number}",
                        'lead_id': existing_lead.id
                    })
                    continue
                    
                phone_number_id = existing_phone.id
            else:
                # Create new phone number record
                new_phone = PhoneNumber(
                    number=phone_number,
                    created_at=datetime.utcnow()
                )
                db.session.add(new_phone)
                db.session.flush()  # Get ID without committing
                phone_number_id = new_phone.id
            
            # Prepare lead data
            lead_data = {
                'phone_number_id': phone_number_id,
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow(),
                'status': LeadStatus.NEW,
                'source': 'import',
                'business_category': business_category or 'general'
            }
            
            # Add available fields from the mapping
            for field, col_name in field_map.items():
                if pd.notna(row[col_name]):  # Check if not NaN
                    value = row[col_name]
                    
                    # Special handling for certain fields
                    if field == 'interest_level':
                        try:
                            # Convert to int and ensure it's within 1-5 range
                            interest = int(value)
                            lead_data[field] = max(1, min(5, interest))
                        except (ValueError, TypeError):
                            # If conversion fails, use default
                            pass
                    elif field == 'business_category' and value:
                        # Normalize category names
                        category_mapping = {
                            'real estate': 'real_estate',
                            'realestate': 'real_estate',
                            'נדל"ן': 'real_estate',
                            'נדלן': 'real_estate',
                            'web': 'web_development',
                            'development': 'web_development',
                            'web dev': 'web_development',
                            'webdev': 'web_development',
                            'פיתוח': 'web_development',
                            'אתרים': 'web_development',
                            'פיתוח אתרים': 'web_development',
                            'education': 'education',
                            'training': 'education',
                            'הדרכה': 'education',
                            'הדרכות': 'education',
                            'קורס': 'education',
                            'קורסים': 'education',
                        }
                        
                        lower_value = str(value).lower()
                        lead_data[field] = category_mapping.get(lower_value, value)
                    else:
                        # Standard field assignment
                        lead_data[field] = value
            
            # Create custom fields for any additional columns
            custom_fields = {}
            for col in df.columns:
                # Skip if column was already mapped to a standard field
                if col == phone_column or col in [mapped_col for mapped_col in field_map.values()]:
                    continue
                    
                if pd.notna(row[col]):
                    # Add to custom fields
                    custom_fields[col] = row[col]
            
            if custom_fields:
                lead_data['custom_fields'] = json.dumps(custom_fields)
            
            # Create new lead
            new_lead = Lead(**lead_data)
            db.session.add(new_lead)
            db.session.flush()  # Get ID without committing
            
            results['imported'] += 1
            results['details'].append({
                'status': 'imported',
                'lead_id': new_lead.id,
                'phone_number': phone_number
            })
            
        except Exception as e:
            results['errors'] += 1
            results['details'].append({
                'status': 'error',
                'reason': str(e),
                'row': row.to_dict()
            })
            logger.error(f"Error importing lead: {str(e)}", exc_info=True)
            db.session.rollback()
    
    try:
        # Commit all successful imports
        db.session.commit()
        results['status'] = 'success'
        results['message'] = f"Successfully imported {results['imported']} leads"
    except Exception as e:
        db.session.rollback()
        results['status'] = 'error'
        results['message'] = f"Error committing data: {str(e)}"
        logger.error(f"Error committing imported leads: {str(e)}", exc_info=True)
    
    return results
