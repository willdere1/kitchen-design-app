import os
import uuid
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file, send_from_directory, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename, safe_join
from PIL import Image
import paypalrestsdk
import stripe

from config import Config
from models import db, User, KitchenDesign, Cart, Purchase, PaymentTransaction
from forms import LoginForm, RegistrationForm, DesignUploadForm, CheckoutForm

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# Configure PayPal
paypalrestsdk.configure({
    "mode": app.config['PAYPAL_MODE'],
    "client_id": app.config['PAYPAL_CLIENT_ID'],
    "client_secret": app.config['PAYPAL_CLIENT_SECRET']
})

# Configure Stripe
stripe.api_key = app.config['STRIPE_SECRET_KEY']

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def save_design_image(file):
    #print(f"Processing file: {file.filename}")
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4()}_{filename}"
        
        upload_dir = app.config['UPLOAD_FOLDER']
        os.makedirs(upload_dir, exist_ok=True, mode=0o755)
        
        filepath = os.path.join(upload_dir, unique_filename)
        print(f"Saving to: {filepath}")
        
        try:
            file.save(filepath)
            #print(f"File saved successfully: {filepath}")
            return unique_filename
                
        except Exception as save_error:
            #print(f"File save error: {save_error}")
            return None
    
    print("File not allowed or no file")
    return None

# Route to serve uploaded files
@app.route('/uploads/designs/<filename>')
def uploaded_file(filename):
    upload_dir = app.config['UPLOAD_FOLDER']
    file_path = safe_join(upload_dir, filename)
    if not file_path:
        app.logger.error("safe_join rejected path: %s / %s", upload_dir, filename)
        abort(403)
    if not os.path.exists(file_path):
        app.logger.error("File not found: %s", file_path)
        abort(404)
    return send_file(file_path)

@app.after_request
def set_cache_headers(response):
    """Disable caching in development"""
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

# ========== ROUTES ==========

@app.route('/')
def index():
    try:
        designs = KitchenDesign.query.filter_by(is_active=True).order_by(KitchenDesign.created_at.desc()).limit(6).all()
        return render_template('index.html', designs=designs)
    except Exception as e:
        print(f"Error in index route: {e}")
        return render_template('index.html', designs=[])

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        if form.password.data != form.confirm_password.data:
            flash('Passwords do not match', 'danger')
            return render_template('register.html', form=form)
        
        user = User(
            username=form.username.data,
            email=form.email.data
        )
        user.set_password(form.password.data)
        
        try:
            db.session.add(user)
            db.session.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            flash('Registration failed. Username or email may already exist.', 'danger')
    
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        
        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('Login failed. Check username and password.', 'danger')
    
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been successfully logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/browse')
def browse_designs():
    try:
        page = request.args.get('page', 1, type=int)
        designs = KitchenDesign.query.filter_by(is_active=True).order_by(KitchenDesign.created_at.desc()).paginate(
            page=page, per_page=12, error_out=False
        )
        return render_template('browse.html', designs=designs)
    except Exception as e:
        print(f"Error in browse route: {e}")
        return render_template('browse.html', designs=[])

@app.route('/design/<int:design_id>')
def design_detail(design_id):
    try:
        design = KitchenDesign.query.get_or_404(design_id)
        if not design.is_active and not current_user.is_admin:
            flash('Design not available.', 'danger')
            return redirect(url_for('browse_designs'))
        
        in_cart = False
        purchased = False
        if current_user.is_authenticated:
            in_cart = Cart.query.filter_by(user_id=current_user.id, design_id=design_id).first() is not None
            purchased = Purchase.query.filter_by(user_id=current_user.id, design_id=design_id).first() is not None
        
        return render_template('design_detail.html', design=design, in_cart=in_cart, purchased=purchased)
    except Exception as e:
        print(f"Error in design_detail route: {e}")
        flash('Error loading design details.', 'danger')
        return redirect(url_for('browse_designs'))

@app.route('/add_to_cart/<int:design_id>')
@login_required
def add_to_cart(design_id):
    try:
        design = KitchenDesign.query.get_or_404(design_id)
        
        existing_cart_item = Cart.query.filter_by(user_id=current_user.id, design_id=design_id).first()
        if existing_cart_item:
            flash('Design already in cart.', 'info')
            return redirect(url_for('design_detail', design_id=design_id))
        
        existing_purchase = Purchase.query.filter_by(user_id=current_user.id, design_id=design_id).first()
        if existing_purchase:
            flash('You have already purchased this design.', 'info')
            return redirect(url_for('design_detail', design_id=design_id))
        
        cart_item = Cart(user_id=current_user.id, design_id=design_id)
        db.session.add(cart_item)
        db.session.commit()
        
        flash('Design added to cart.', 'success')
        return redirect(url_for('design_detail', design_id=design_id))
    except Exception as e:
        print(f"Error in add_to_cart route: {e}")
        flash('Error adding design to cart.', 'danger')
        return redirect(url_for('design_detail', design_id=design_id))

@app.route('/remove_from_cart/<int:cart_id>')
@login_required
def remove_from_cart(cart_id):
    try:
        cart_item = Cart.query.get_or_404(cart_id)
        
        if cart_item.user_id != current_user.id:
            flash('Unauthorized action.', 'danger')
            return redirect(url_for('cart'))
        
        db.session.delete(cart_item)
        db.session.commit()
        
        flash('Design removed from cart.', 'success')
        return redirect(url_for('cart'))
    except Exception as e:
        print(f"Error in remove_from_cart route: {e}")
        flash('Error removing design from cart.', 'danger')
        return redirect(url_for('cart'))

@app.route('/cart')
@login_required
def cart():
    try:
        cart_items = Cart.query.filter_by(user_id=current_user.id).join(KitchenDesign).all()
        total_amount = sum(item.design.price for item in cart_items)
        return render_template('cart.html', cart_items=cart_items, total_amount=total_amount)
    except Exception as e:
        print(f"Error in cart route: {e}")
        return render_template('cart.html', cart_items=[], total_amount=0)

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    try:
        cart_items = Cart.query.filter_by(user_id=current_user.id).all()
        
        if not cart_items:
            flash('Your cart is empty.', 'warning')
            return redirect(url_for('cart'))
        
        total_amount = sum(item.design.price for item in cart_items)
        form = CheckoutForm()
        
        if form.validate_on_submit():
            payment_method = form.payment_method.data
            
            if payment_method == 'paypal':
                return redirect(url_for('create_paypal_payment', total=total_amount))
            elif payment_method == 'stripe':
                return redirect(url_for('stripe_checkout', total=total_amount))
        
        return render_template('checkout.html', form=form, total_amount=total_amount, cart_items=cart_items)
    except Exception as e:
        print(f"Error in checkout route: {e}")
        flash('Error during checkout.', 'danger')
        return redirect(url_for('cart'))

@app.route('/my-designs')
@login_required
def my_designs():
    try:
        purchases = Purchase.query.filter_by(user_id=current_user.id).join(KitchenDesign).all()
        return render_template('my_designs.html', purchases=purchases)
    except Exception as e:
        print(f"Error in my_designs route: {e}")
        return render_template('my_designs.html', purchases=[])

@app.route('/download-design/<int:purchase_id>')
@login_required
def download_design(purchase_id):
    try:
        purchase = Purchase.query.get_or_404(purchase_id)
        
        if purchase.user_id != current_user.id:
            flash('Unauthorized access.', 'danger')
            return redirect(url_for('my_designs'))
        
        design = purchase.design
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], design.image_filename)
        
        if not os.path.exists(file_path):
            flash('Design file not found.', 'danger')
            return redirect(url_for('my_designs'))
        
        return send_file(file_path, as_attachment=True, download_name=f"kitchen_design_{design.id}_{design.image_filename}")
    except Exception as e:
        print(f"Error in download_design route: {e}")
        flash('Error downloading design.', 'danger')
        return redirect(url_for('my_designs'))

# Admin Routes
@app.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    try:
        designs = KitchenDesign.query.all()
        users = User.query.all()
        purchases = Purchase.query.all()
        return render_template('admin.html', designs=designs, users=users, purchases=purchases)
    except Exception as e:
        print(f"Error in admin_dashboard route: {e}")
        return render_template('admin.html', designs=[], users=[], purchases=[])

@app.route('/admin/upload-design', methods=['GET', 'POST'])
@login_required
def admin_upload_design():
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    form = DesignUploadForm()
    
    if form.validate_on_submit():
        print("Form validated successfully")
        
        if not form.image.data:
            flash('No file selected.', 'danger')
            return render_template('upload_design.html', form=form)
        
        print(f"File received: {form.image.data.filename}")
        
        try:
            image_filename = save_design_image(form.image.data)
            print(f"Image saved as: {image_filename}")
            
            if image_filename:
                design = KitchenDesign(
                    title=form.title.data,
                    description=form.description.data,
                    image_filename=image_filename,
                    square_footage=form.square_footage.data,
                    ovens_count=form.ovens_count.data,
                    burners_count=form.burners_count.data,
                    range_hood_type=form.range_hood_type.data,
                    price=form.price.data,
                    created_by=current_user.id
                )
                
                db.session.add(design)
                db.session.commit()
                
                flash('Design uploaded successfully!', 'success')
                return redirect(url_for('admin_dashboard'))
            else:
                flash('Error saving image file.', 'danger')
                
        except Exception as e:
            print(f"Error during upload: {str(e)}")
            flash(f'Error uploading design: {str(e)}', 'danger')
    else:
        if form.errors:
            print("Form validation errors:", form.errors)
    
    return render_template('upload_design.html', form=form)

@app.route('/admin/toggle-design/<int:design_id>')
@login_required
def admin_toggle_design(design_id):
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    try:
        design = KitchenDesign.query.get_or_404(design_id)
        design.is_active = not design.is_active
        db.session.commit()
        
        status = "activated" if design.is_active else "deactivated"
        flash(f'Design {status} successfully.', 'success')
        return redirect(url_for('admin_dashboard'))
    except Exception as e:
        print(f"Error in admin_toggle_design route: {e}")
        flash('Error updating design status.', 'danger')
        return redirect(url_for('admin_dashboard'))

@app.errorhandler(403)
def handle_403(error):
    app.logger.error("403 Forbidden: %s %s | user=%s", request.method, request.path, getattr(current_user, 'id', None))
    return render_template('403.html'), 403

# Initialize database
def create_tables():
    with app.app_context():
        try:
            db.create_all()
            
            # Create admin user if not exists
            admin = User.query.filter_by(username='admin').first()
            if not admin:
                admin = User(
                    username='admin',
                    email='admin@kitchendesigns.com',
                    is_admin=True
                )
                admin.set_password('admin123')
                db.session.add(admin)
                db.session.commit()
                print("Admin user created successfully")
            else:
                print("Admin user already exists")
                
        except Exception as e:
            print(f"Error creating tables: {e}")

# Clear Jinja cache on startup
if os.path.exists('.jinja_cache'):
    import shutil
    shutil.rmtree('.jinja_cache', ignore_errors=True)

create_tables()

                
if __name__ == '__main__':
    print("Starting Flask application...")
    print(f"CWD: {os.getcwd()}")
    print(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    print(f"Database URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
    app.run(debug=True)

@app.route('/force-logout')
def force_logout():
    """Force logout any user and clear session"""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))
