from app import create_app, db
from app.models.product import Product, product_lens
from app.models.lens import Lens
from app.models.user import User
from app.models.order import Order

app = create_app()

@app.cli.command("init-db")
def init_db():
    """Initialize the database."""
    with app.app_context():
        db.drop_all()
        db.create_all()
        
        # Create admin user
        admin = User(username='admin', email='admin@clearvision.co.ke')
        admin.set_password('admin123')
        db.session.add(admin)
        
        # Create default lenses
        lenses = [
            Lens(name="Normal/Standard", type="normal", description="Clear vision for everyday use", price=800, features="Durable,Basic"),
            Lens(name="Anti-Blue Light", type="antiblue", description="Blocks harmful blue light from screens", price=1500, features="Screen protection,Better sleep"),
            Lens(name="Photochromatic", type="photochromatic", description="Adjusts to light conditions automatically", price=2500, features="Auto-darkening,UV protection"),
            Lens(name="Photomax", type="photomax", description="Maximum UV protection for bright sun", price=3000, features="Max UV block,Glare reduction"),
            Lens(name="Thin Lenses", type="thin", description="Lightweight lenses for strong prescriptions", price=2000, features="40% thinner,Lightweight"),
            Lens(name="Bifocals", type="bifocal", description="Dual vision for near and far", price=2800, features="Dual focus,Convenient")
        ]
        
        for lens in lenses:
            db.session.add(lens)
        
        db.session.commit()
        print("Database initialized with admin user and lenses!")
        print("Login: admin / admin123")

@app.cli.command("reset-db")
def reset_db():
    """Reset database (WARNING: Deletes all data)."""
    with app.app_context():
        db.drop_all()
        db.create_all()
        print("Database reset complete!")

if __name__ == '__main__':
    with app.app_context():
        print("Database location:", app.config['SQLALCHEMY_DATABASE_URI'])
        print("Tables:", db.metadata.tables.keys())