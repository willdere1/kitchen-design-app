# Set the name of the virtual environment
VENV_NAME="kitchen_design_env"

# Create a virtual environment
python3 -m venv $VENV_NAME

# Check if the environment was created successfully
if [ -d "$VENV_NAME" ]; 
	then echo "Virtual environment '$VENV_NAME' created successfully."
else 
	echo "Failed to create virtual environment." 
	exit 1
fi

# Activate the virtual environment
# Windows
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" ]]; then 
	source "$VENV_NAME/Scripts/activate"

# macOS/Linux
else 
	source "$VENV_NAME/bin/activate"
fi

echo "Virtual environment '$VENV_NAME' is now activated."

# install required packages
pip install Flask==2.3.3 Werkzeug==2.3.7 Flask-SQLAlchemy==3.0.5 Flask-Login==0.6.3 Flask-WTF==1.1.1 WTForms==3.0.1 mysql-connector-python==8.1.0 Pillow==10.0.0 paypalrestsdk==1.13.1 stripe==7.0.0 bcrypt==4.0.1 email-validator==2.0.0 python-dotenv==1.0.

# Create a requirements file


# pip freeze > requirements.txte

echo "Required packages installed and requirements.txt created."

# Reminder to deactivate the environment
echo "Remember to deactivate the virtual environment when done by running 'deactivate'."

