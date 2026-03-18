from app import db
from datetime import datetime

# Association table MUST be defined before the models
product_lens = db.Table('product_lens',
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
    db.Column('lens_id', db.Integer, db.ForeignKey('lenses.id'), primary_key=True)
)

class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    image_filename = db.Column(db.String(255))
    # REMOVED: category and style fields
    color = db.Column(db.String(50))
    size = db.Column(db.String(20))
    material = db.Column(db.String(50))
    stock = db.Column(db.Integer, default=10)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Use string reference for Lens to avoid circular import issues
    compatible_lenses = db.relationship('Lens', 
                                      secondary=product_lens,
                                      back_populates='compatible_frames',
                                      lazy='dynamic')
    
    def __repr__(self):
        return f'<Product {self.name}>'
    
    def get_final_price(self, lens_id=None):
        if lens_id:
            lens = Lens.query.get(lens_id)
            if lens:
                return self.price + lens.price
        return self.price