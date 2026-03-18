from app import create_app, db
from app.models.product import Product
from app.models.lens import Lens
from app.models.user import User

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'Product': Product,
        'Lens': Lens,
        'User': User
    }

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)