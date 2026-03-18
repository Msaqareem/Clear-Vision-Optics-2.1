from app import db

class Lens(db.Model):
    __tablename__ = 'lenses'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    features = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    
    compatible_frames = db.relationship('Product', 
                                       secondary='product_lens',
                                       back_populates='compatible_lenses',
                                       lazy='dynamic')
    
    def __repr__(self):
        return f'<Lens {self.name}>'
    
    @staticmethod
    def get_lens_types():
        return {
            'normal': 'Normal/Standard Lenses',
            'antiblue': 'Anti-Blue Light',
            'photochromatic': 'Photochromatic',
            'photomax': 'Photomax',
            'thin': 'Thin Lenses',
            'bifocal': 'Bifocals'
        }