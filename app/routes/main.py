from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from app.models.product import Product
from app.models.lens import Lens
from app.models.order import Order
from app import db

bp = Blueprint('main', __name__)

WHATSAPP_BUSINESS_NUMBER = "254725884252"  # Your WhatsApp number
TILL_NUMBER = "3089721"


@bp.route('/')
def index():
    """Home page with featured products"""
    featured_products = Product.query.filter_by(is_active=True).limit(8).all()
    lens_types = Lens.get_lens_types()
    return render_template('index.html', products=featured_products, lens_types=lens_types)


@bp.route('/about')
def about():
    """About page"""
    return render_template('about.html')


@bp.route('/products')
def products():
    """Product listing page with optional lens type filtering"""
    page = request.args.get('page', 1, type=int)
    lens_type = request.args.get('lens_type', None)
    
    query = Product.query.filter_by(is_active=True)
    
    # Filter by compatible lens type if specified
    if lens_type:
        lens = Lens.query.filter_by(type=lens_type).first()
        if lens:
            query = query.filter(Product.compatible_lenses.contains(lens))
    
    products = query.paginate(page=page, per_page=12, error_out=False)
    lens_types = Lens.get_lens_types()
    
    return render_template('products/list.html', 
                         products=products, 
                         lens_types=lens_types,
                         current_lens=lens_type)


@bp.route('/product/<int:id>')
def product_detail(id):
    """Single product detail page with compatible lenses"""
    product = Product.query.get_or_404(id)
    # Get only lenses compatible with this product
    lenses = product.compatible_lenses.filter_by(is_active=True).all()
    return render_template('products/detail.html', product=product, lenses=lenses)


@bp.route('/order/<int:product_id>', methods=['GET', 'POST'])
def order(product_id):
    """Order form page - lens selection is OPTIONAL"""
    product = Product.query.get_or_404(product_id)
    lenses = Lens.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        # Get contact information (required)
        customer_name = request.form.get('customer_name', '').strip()
        customer_phone = request.form.get('customer_phone', '').strip()
        customer_email = request.form.get('customer_email', '').strip()
        notes = request.form.get('notes', '').strip()
        
        # Validate required fields
        if not customer_name or not customer_phone:
            flash('Name and phone number are required', 'error')
            return render_template('products/order.html', product=product, lenses=lenses)
        
        # Lens is OPTIONAL - get from form
        lens_id = request.form.get('lens_id')
        lens = None
        lens_price = 0
        
        if lens_id:
            lens = Lens.query.get(lens_id)
            if lens and lens.is_active:
                lens_price = lens.price
            else:
                # Invalid lens ID provided, ignore it
                lens = None
                lens_price = 0
        
        # Calculate total price: frame + optional lens
        total_price = product.price + lens_price
        
        # Create order with payment_status = 'awaiting_payment'
        order = Order(
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=customer_email if customer_email else None,
            product_id=product_id,
            lens_id=lens.id if lens else None,  # Can be None for frame-only orders
            total_price=total_price,
            prescription_left=request.form.get('prescription_left', '').strip() or None,
            prescription_right=request.form.get('prescription_right', '').strip() or None,
            pupillary_distance=request.form.get('pupillary_distance', '').strip() or None,
            status='pending',
            payment_status='awaiting_payment',  # NEW: Track payment state
            notes=notes if notes else None
        )
        
        try:
            db.session.add(order)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating order: {str(e)}', 'error')
            return render_template('products/order.html', product=product, lenses=lenses)
        
        # Store order ID in session for payment verification
        session['pending_order_id'] = order.id
        
        flash('Order created successfully! Please complete payment.', 'success')
        return redirect(url_for('main.payment_instructions', order_id=order.id))
    
    # GET request - pre-select lens if passed via query param
    preselected_lens_id = request.args.get('lens_id', type=int)
    
    return render_template('products/order.html', 
                         product=product, 
                         lenses=lenses,
                         preselected_lens_id=preselected_lens_id)


@bp.route('/payment-instructions/<int:order_id>')
def payment_instructions(order_id):
    """Display M-Pesa payment instructions for pending order"""
    order = Order.query.get_or_404(order_id)
    
    # Security: Verify this is the user's pending order
    if session.get('pending_order_id') != order_id:
        flash('Invalid order access', 'error')
        return redirect(url_for('main.index'))
    
    # Only show instructions for unpaid orders
    if order.payment_status != 'awaiting_payment':
        flash('This order has already been processed', 'info')
        return redirect(url_for('main.index'))
    
    whatsapp_link = f"https://wa.me/{WHATSAPP_BUSINESS_NUMBER}?text=I%20have%20paid%20for%20order%20%23{order.id}%20-%20{order.customer_name}"
    
    return render_template('products/payment_instructions.html', 
                         order=order, 
                         till_number=TILL_NUMBER,
                         whatsapp_link=whatsapp_link,
                         whatsapp_number=WHATSAPP_BUSINESS_NUMBER)


@bp.route('/confirm-payment/<int:order_id>', methods=['POST'])
def confirm_payment(order_id):
    """Customer confirms they have sent M-Pesa payment"""
    order = Order.query.get_or_404(order_id)
    
    # Security check
    if session.get('pending_order_id') != order_id:
        flash('Invalid order access', 'error')
        return redirect(url_for('main.index'))
    
    # Update order status
    order.payment_status = 'paid'
    order.status = 'processing'  # Auto-move to processing after payment confirmation
    db.session.commit()
    
    # Clear pending order from session
    session.pop('pending_order_id', None)
    
    flash('Payment confirmation received! We will verify your M-Pesa transaction and process your order shortly. Thank you!', 'success')
    return redirect(url_for('main.index'))


@bp.route('/lenses')
def lenses_info():
    """Information page about available lens types"""
    lenses = Lens.query.filter_by(is_active=True).all()
    lens_types = Lens.get_lens_types()
    return render_template('products/lenses.html', lenses=lenses, lens_types=lens_types)


@bp.route('/api/product/<int:product_id>/price')
def get_product_price(product_id):
    """API endpoint to calculate product price with optional lens (for AJAX)"""
    product = Product.query.get_or_404(product_id)
    lens_id = request.args.get('lens_id', type=int)
    
    base_price = product.price
    lens_price = 0
    
    if lens_id:
        lens = Lens.query.get(lens_id)
        if lens and lens.is_active:
            lens_price = lens.price
    
    return {
        'frame_price': base_price,
        'lens_price': lens_price,
        'total_price': base_price + lens_price,
        'currency': 'KES'
    }