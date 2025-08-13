"""
טפסים לניהול משתמשים
"""

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, EmailField
from wtforms.validators import DataRequired, Length, Email, EqualTo, Optional, ValidationError
from flask_login import current_user
from models import User


class UserProfileForm(FlaskForm):
    """טופס עריכת פרופיל משתמש"""
    username = StringField('שם משתמש', validators=[
        DataRequired(message='שם משתמש הוא שדה חובה'),
        Length(min=3, max=50, message='שם המשתמש חייב להיות בין 3-50 תווים')
    ])
    email = EmailField('כתובת אימייל', validators=[
        DataRequired(message='כתובת אימייל הוא שדה חובה'),
        Email(message='כתובת אימייל לא תקינה')
    ])
    full_name = StringField('שם מלא', validators=[
        Optional(),
        Length(max=100, message='השם המלא לא יכול להיות יותר מ-100 תווים')
    ])
    
    def validate_username(self, username):
        if username.data != current_user.username:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('שם המשתמש כבר קיים במערכת')
    
    def validate_email(self, email):
        if email.data != current_user.email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('כתובת האימייל כבר קיימת במערכת')


class ChangePasswordForm(FlaskForm):
    """טופס שינוי סיסמה"""
    current_password = PasswordField('סיסמה נוכחית', validators=[
        DataRequired(message='יש להזין את הסיסמה הנוכחית')
    ])
    new_password = PasswordField('סיסמה חדשה', validators=[
        DataRequired(message='יש להזין סיסמה חדשה'),
        Length(min=8, message='הסיסמה החדשה חייבת להכיל לפחות 8 תווים')
    ])
    confirm_password = PasswordField('אימות סיסמה חדשה', validators=[
        DataRequired(message='יש לאמת את הסיסמה החדשה'),
        EqualTo('new_password', message='הסיסמאות לא תואמות')
    ])
    
    def validate_current_password(self, current_password):
        if not current_user.check_password(current_password.data):
            raise ValidationError('הסיסמה הנוכחית שגויה')