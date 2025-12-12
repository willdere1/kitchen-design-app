# Kitchen Design App

A Flask web application for uploading and purchasing kitchen design images.

## Features
- User authentication (login/registration)
- Upload kitchen design images
- Shopping cart functionality
- Payment processing (PayPal & Stripe)
- Admin design management

## Installation

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/kitchen-design-app.git
cd kitchen-design-app

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env  # edit with your keys

# Run
python app.py
```

## Technologies
- Flask
- SQLAlchemy
- PayPal REST SDK
- Stripe
- Flask-Login
- Pillow (image processing)

## License
MIT