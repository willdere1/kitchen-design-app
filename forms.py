from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, SubmitField, IntegerField, FloatField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Email, Length, NumberRange, ValidationError, Optional
from models import User

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired()])
    submit = SubmitField('Register')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already exists. Please choose a different one.')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please use a different one.')

class DesignUploadForm(FlaskForm):
    title = StringField('Design Title', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[Optional()])
    image = FileField('Design Image', validators=[
        FileRequired(message='Please select an image file'),
        FileAllowed(['jpg', 'jpeg', 'png', 'gif', 'webp'], 'Images only! (jpg, jpeg, png, gif, webp)')
    ])
    square_footage = FloatField('Square Footage', validators=[DataRequired(), NumberRange(min=1, max=10000)])
    ovens_count = IntegerField('Number of Ovens', validators=[DataRequired(), NumberRange(min=0, max=10)])
    burners_count = IntegerField('Number of Burners', validators=[DataRequired(), NumberRange(min=0, max=20)])
    range_hood_type = SelectField('Range Hood Type', choices=[
        ('wall_mount', 'Wall Mount'),
        ('island', 'Island'),
        ('under_cabinet', 'Under Cabinet'),
        ('insert', 'Insert'),
        ('downdraft', 'Downdraft'),
        ('custom', 'Custom')
    ], validators=[DataRequired()])
    price = FloatField('Price (USD)', validators=[DataRequired(), NumberRange(min=0.01, max=10000)])
    submit = SubmitField('Upload Design')

class CheckoutForm(FlaskForm):
    payment_method = SelectField('Payment Method', choices=[
        ('paypal', 'PayPal'),
        ('stripe', 'Credit/Debit Card')
    ], validators=[DataRequired()])
    submit = SubmitField('Proceed to Payment')
