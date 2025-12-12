#!/bin/bash
# filepath: /Users/williamdere/PythonPrograms/myproject/set_env.sh

# Set environment variables
export FLASK_APP=app.py
export FLASK_ENV=development
export FLASK_DEBUG=1
export PYTHONPATH="${PWD}"

# Add more variables as needed
export PAYPAL_MODE=sandbox
export PAYPAL_CLIENT_ID=your_client_id
export PAYPAL_CLIENT_SECRET=your_client_secret
export STRIPE_SECRET_KEY=your_stripe_key

export SECRET_KEY='mykitDesPW!'
export MYSQL_HOST='localhost'
export MYSQL_USER='willdere'
export MYSQL_PASSWORD='wdismysqlPW'
export PAYPAL_CLIENT_ID='myPaypalClientId'
export PAYPAL_CLIENT_SECRET='myPaypalSecretPW'
export STRIPE_PUBLISHABLE_KEY='mystripePublishablekey'
export STRIPE_SECRET_KEY='mystripesecretPW'

echo "Environment variables loaded successfully!"
