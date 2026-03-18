from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required
from app.models.product import Product, product_lens
from app.models.lens import Lens
from app.models.order import Order
from app import db
from werkzeug.utils import secure_filename
import os

bp = Blueprint('admin', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@bp.route('/')
@login_required
def dashboard():
    products_count = Product.query.count()
    orders_count = Order.query.count()
    pending_orders = Order.query.filter_by(status='pending').count()
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    return render_template('admin/dashboard.html',
                         products_count=products_count,
                         orders_count=orders_count,
                         pending_orders=pending_orders,
                         recent_orders=recent_orders)

# ========== PRODUCT ROUTES ==========

@bp.route('/products')
@login_required
def products():
    page = request.args.get('page', 1, type=int)
    products = Product.query.order_by(Product.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False)
    return render_template('admin/products.html', products=products)

@bp.route('/product/add', methods=['GET', 'POST'])
@login_required
def add_product():
    lenses = Lens.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price', 0))
        # REMOVED: category and style fields
        color = request.form.get('color')
        size = request.form.get('size')
        material = request.form.get('material')
        stock = int(request.form.get('stock', 10))
        
        selected_lenses = request.form.getlist('lenses')
        
        product = Product(
            name=name,
            description=description,
            price=price,
            color=color,
            size=size,
            material=material,
            stock=stock
        )
        
        # Handle image upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                import time
                filename = f"{int(time.time())}_{filename}"
                file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                product.image_filename = filename
        
        db.session.add(product)
        db.session.flush()
        
        # Add compatible lenses
        if selected_lenses:
            for lens_id_str in selected_lenses:
                try:
                    lens_id = int(lens_id_str)
                    lens = Lens.query.get(lens_id)
                    if lens:
                        product.compatible_lenses.append(lens)
                except ValueError:
                    continue
        else:
            all_lenses = Lens.query.filter_by(is_active=True).all()
            for lens in all_lenses:
                product.compatible_lenses.append(lens)
        
        db.session.commit()
        flash('Product added successfully!', 'success')
        return redirect(url_for('admin.products'))
    
    return render_template('admin/add_product.html', lenses=lenses)

@bp.route('/product/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    product = Product.query.get_or_404(id)
    lenses = Lens.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        product.price = float(request.form.get('price', 0))
        # REMOVED: category and style fields
        product.color = request.form.get('color')
        product.size = request.form.get('size')
        product.material = request.form.get('material')
        product.stock = int(request.form.get('stock', 10))
        product.is_active = bool(request.form.get('is_active'))
        
        selected_lenses = request.form.getlist('lenses')
        
        # Update image if new one uploaded
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                if product.image_filename:
                    old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], product.image_filename)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                
                filename = secure_filename(file.filename)
                import time
                filename = f"{int(time.time())}_{filename}"
                file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                product.image_filename = filename
        
        # Clear and re-add lenses
        db.session.execute(
            product_lens.delete().where(product_lens.c.product_id == product.id)
        )
        
        if selected_lenses:
            for lens_id_str in selected_lenses:
                try:
                    lens_id = int(lens_id_str)
                    lens = Lens.query.get(lens_id)
                    if lens:
                        product.compatible_lenses.append(lens)
                except ValueError:
                    continue
        
        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('admin.products'))
    
    return render_template('admin/edit_product.html', product=product, lenses=lenses)

@bp.route('/product/delete/<int:id>', methods=['POST'])
@login_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    
    if product.image_filename:
        image_path = os.path.join(current_app.config['UPLOAD_FOLDER'], product.image_filename)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('admin.products'))

# ========== ORDER ROUTES (FIXED - NO DUPLICATES) ==========

@bp.route('/orders')
@login_required
def orders():
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status')
    payment_filter = request.args.get('payment')
    
    query = Order.query.order_by(Order.created_at.desc())
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    if payment_filter:
        query = query.filter_by(payment_status=payment_filter)
    
    orders = query.paginate(page=page, per_page=20, error_out=False)
    return render_template('admin/orders.html', orders=orders)

@bp.route('/order/<int:id>/update', methods=['POST'])
@login_required
def update_order(id):
    order = Order.query.get_or_404(id)
    order.status = request.form.get('status')
    db.session.commit()
    flash('Order status updated!', 'success')
    return redirect(url_for('admin.orders', **request.args))

@bp.route('/order/<int:id>/confirm-payment', methods=['POST'])
@login_required
def confirm_payment(id):
    """Admin confirms payment received"""
    order = Order.query.get_or_404(id)
    order.payment_status = 'confirmed'
    order.status = 'processing'
    db.session.commit()
    flash('Payment confirmed! Order moved to processing.', 'success')
    return redirect(url_for('admin.orders'))