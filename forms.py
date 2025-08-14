"""
טפסים למערכת הניהול - כולל חשבוניות ותשלומים
"""

from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, FloatField, IntegerField, DateField, SelectField, BooleanField
from wtforms.fields import FieldList, FormField
from wtforms.validators import DataRequired, Optional, NumberRange, Length, Email
from flask_wtf.form import FlaskForm as Form


class InvoiceItemForm(FlaskForm):
    """טופס פריט בחשבונית"""
    product_id = IntegerField('מוצר', validators=[Optional()])
    description = StringField('תיאור', validators=[DataRequired(), Length(max=500)])
    quantity = FloatField('כמות', validators=[DataRequired(), NumberRange(min=0.01)], default=1.0)
    unit_price = FloatField('מחיר יחידה', validators=[DataRequired(), NumberRange(min=0)])
    discount_percentage = FloatField('אחוז הנחה', validators=[Optional(), NumberRange(min=0, max=100)], default=0)
    notes = TextAreaField('הערות', validators=[Optional()])


class InvoiceForm(FlaskForm):
    """טופס יצירת/עריכת חשבונית"""
    customer_id = IntegerField('לקוח', validators=[DataRequired()])
    title = StringField('כותרת', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('תיאור', validators=[Optional()])
    business_category = SelectField('קטגוריית עסק', 
                                   choices=[
                                       ('web_development', 'פיתוח אתרים'),
                                       ('real_estate', 'נדל"ן'),
                                       ('education', 'הדרכות'),
                                       ('general', 'כללי')
                                   ],
                                   validators=[Optional()])
    due_days = IntegerField('ימים לתשלום', validators=[Optional(), NumberRange(min=1, max=365)], default=30)
    notes = TextAreaField('הערות', validators=[Optional()])
    terms_conditions = TextAreaField('תנאי תשלום', validators=[Optional()])
    
    # פריטים יתווספו דינמית בצד הלקוח


class PaymentForm(FlaskForm):
    """טופס רישום תשלום"""
    amount = FloatField('סכום תשלום', validators=[DataRequired(), NumberRange(min=0.01)])
    payment_method = SelectField('אמצעי תשלום',
                                choices=[
                                    ('bank_transfer', 'העברה בנקאית'),
                                    ('credit_card', 'כרטיס אשראי'),
                                    ('cash', 'מזומן'),
                                    ('check', 'צ\'ק'),
                                    ('paypal', 'PayPal'),
                                    ('other', 'אחר')
                                ],
                                validators=[DataRequired()],
                                default='bank_transfer')
    reference_number = StringField('מספר אסמכתא', validators=[Optional(), Length(max=100)])
    payment_date = DateField('תאריך תשלום', validators=[Optional()])
    notes = TextAreaField('הערות', validators=[Optional()])


class CustomerForm(FlaskForm):
    """טופס לקוח"""
    name = StringField('שם', validators=[DataRequired(), Length(max=200)])
    email = StringField('אימייל', validators=[Optional(), Email(), Length(max=255)])
    phone_number = StringField('מספר טלפון', validators=[Optional(), Length(max=20)])
    address = TextAreaField('כתובת', validators=[Optional()])
    city = StringField('עיר', validators=[Optional(), Length(max=100)])
    business_category = SelectField('קטגוריית עסק',
                                   choices=[
                                       ('web_development', 'פיתוח אתרים'),
                                       ('real_estate', 'נדל"ן'),
                                       ('education', 'הדרכות'),
                                       ('general', 'כללי')
                                   ],
                                   validators=[Optional()])
    brand_id = SelectField('מותג', coerce=int, validators=[Optional()])
    notes = TextAreaField('הערות', validators=[Optional()])


class ProductForm(FlaskForm):
    """טופס מוצר/שירות"""
    name = StringField('שם המוצר', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('תיאור', validators=[Optional()])
    short_description = StringField('תיאור קצר', validators=[Optional(), Length(max=500)])
    sku = StringField('מק"ט', validators=[Optional(), Length(max=50)])
    price = FloatField('מחיר', validators=[DataRequired(), NumberRange(min=0)])
    sale_price = FloatField('מחיר מבצע', validators=[Optional(), NumberRange(min=0)])
    cost = FloatField('מחיר עלות', validators=[Optional(), NumberRange(min=0)])
    category = SelectField('קטגוריה',
                          choices=[
                              ('real_estate', 'נדל"ן'),
                              ('web_development', 'פיתוח אתרים'),
                              ('education', 'הדרכות'),
                              ('consultation', 'ייעוץ'),
                              ('general', 'כללי')
                          ],
                          validators=[DataRequired()])
    business_category = SelectField('עסק',
                                   choices=[
                                       ('web_development', 'פיתוח אתרים'),
                                       ('real_estate', 'נדל"ן'),
                                       ('education', 'הדרכות'),
                                       ('general', 'כללי')
                                   ],
                                   validators=[Optional()])
    brand_id = IntegerField('מותג', validators=[Optional()])
    duration = StringField('משך זמן', validators=[Optional(), Length(max=50)])
    delivery_time = StringField('זמן אספקה', validators=[Optional(), Length(max=100)])
    is_active = BooleanField('פעיל', default=True)
    is_service = BooleanField('שירות', default=False)
    is_featured = BooleanField('מומלץ', default=False)
    tax_rate = FloatField('שיעור מע"מ', validators=[Optional(), NumberRange(min=0, max=100)], default=17.0)
    notes = TextAreaField('הערות', validators=[Optional()])


class CampaignForm(FlaskForm):
    """טופס קמפיין SMS"""
    name = StringField('שם הקמפיין', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('תיאור', validators=[Optional()])
    message_template = TextAreaField('תבנית הודעה', validators=[DataRequired(), Length(max=1000)])
    business_category = SelectField('קטגוריית עסק',
                                   choices=[
                                       ('web_development', 'פיתוח אתרים'),
                                       ('real_estate', 'נדל"ן'),
                                       ('education', 'הדרכות'),
                                       ('general', 'כללי')
                                   ],
                                   validators=[DataRequired()])
    target_audience = SelectField('קהל יעד',
                                 choices=[
                                     ('all', 'כל הלקוחות'),
                                     ('active', 'לקוחות פעילים'),
                                     ('leads', 'לידים'),
                                     ('former', 'לקוחות לשעבר'),
                                     ('custom', 'מותאם אישית')
                                 ],
                                 validators=[DataRequired()],
                                 default='active')
    scheduled_time = DateField('תאריך שליחה', validators=[Optional()])
    notes = TextAreaField('הערות', validators=[Optional()])


class LoginForm(FlaskForm):
    """טופס התחברות"""
    username = StringField('שם משתמש', validators=[DataRequired(), Length(max=80)])
    password = StringField('סיסמה', validators=[DataRequired(), Length(max=200)])
    remember = BooleanField('זכור אותי', validators=[Optional()])
    remember = BooleanField('זכור אותי', default=False)


class CreateAdminForm(FlaskForm):
    """טופס יצירת מנהל"""
    username = StringField('שם משתמש', validators=[DataRequired(), Length(max=80)])
    password = StringField('סיסמה', validators=[DataRequired(), Length(min=6, max=200)])
    confirm_password = StringField('אישור סיסמה', validators=[DataRequired(), Length(min=6, max=200)])