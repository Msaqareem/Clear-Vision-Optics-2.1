from app import db
from datetime import datetime

class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False)
    customer_phone = db.Column(db.String(20), nullable=False)
    customer_email = db.Column(db.String(120))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    lens_id = db.Column(db.Integer, db.ForeignKey('lenses.id'), nullable=True)  # CHANGED: nullable=True
    total_price = db.Column(db.Float, nullable=False)
    prescription_left = db.Column(db.String(50))
    prescription_right = db.Column(db.String(50))
    pupillary_distance = db.Column(db.String(20))
    status = db.Column(db.String(20), default='pending')  # pending, processing, ready, completed
    payment_status = db.Column(db.String(20), default='awaiting_payment')  # NEW: awaiting_payment, paid, confirmed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)
    
    # Relationships
    product = db.relationship('Product')
    lens = db.relationship('Lens')
    
    def __repr__(self):
        return f'<Order {self.id}>'
    
    def get_whatsapp_link(self):
        """Generate WhaatsApp click-to-chat link for order notification"""
        message = f"Hello Clear Vision Optics! I have placed an order #{self.id} for {self.product.name} (KES {self.total_price:.0f}). I have made the payment via M-Pesa to Till Number 3089721. Please confirm my order. Thank you!"
        return f"https://wa.me/254725884252?text={message.replace(' ', '%20')}"