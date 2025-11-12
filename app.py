from flask import Flask, request, jsonify, Blueprint
from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow
from marshmallow import ValidationError, fields, validate
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema


app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql://root:Jmw602812!!1@localhost:3306/book_db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
ma = Marshmallow(app)

class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(50))
    pages = db.Column(db.Integer, nullable=False)

class BookSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Book
        load_instance = True
        sqla_session = db.session
    
    title = fields.String(required=True, validate=validate.Length(min=1, max=100))
    pages = fields.Integer(required=True)

book_schema = BookSchema()
books_schema = BookSchema(many=True)

class Author(db.Model):
    __tablename__ = 'authors'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    
    def __init__(self, name, email=None, bio=None):
        self.name = name
        self.email = email
        self.bio = bio
    
    def __repr__(self):
        return f'<Author {self.name}>'

class AuthorSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Author
        load_instance = True
    
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    email = fields.String(validate=validate.Length(max=100), allow_none=True)
    bio = fields.String(allow_none=True)

# Initialize schemas
author_schema = AuthorSchema()
authors_schema = AuthorSchema(many=True)
######################################################################################################################################
################################################################ BOOK ROUTES #########################################################
######################################################################################################################################
@app.route("/books", methods=["POST"])
def create_book():
    try:
        book = book_schema.load(request.json)
        db.session.add(book)
        db.session.commit()
        return jsonify(book_schema.dump(book)), 201
    except ValidationError as err:
        return {"errors": err.messages}, 400
    except Exception as e:
        return {"error": str(e)}, 500

@app.route("/books", methods=["GET"])
def get_books():
    books = Book.query.all()
    return jsonify(books_schema.dump(books))

@app.route("/books/<int:id>", methods=["GET"])
def get_book(id):
    book = Book.query.get_or_404(id)
    return jsonify(book_schema.dump(book))

@app.route("/books/<int:id>", methods=["PUT"])
def update_book(id):
    book = Book.query.get_or_404(id)
    data = request.get_json()
    
    if not data:
        return {"error": "No data provided"}, 400
    
    book.title = data.get("title", book.title)
    book.author = data.get("author", book.author)
    book.pages = data.get("pages", book.pages)
    db.session.commit()
    return jsonify(book_schema.dump(book))

@app.route("/books/<int:id>", methods=["DELETE"])
def delete_book(id):
    book = Book.query.get_or_404(id)
    db.session.delete(book)
    db.session.commit()
    return {"message": "Book deleted successfully"}, 200

author_bp = Blueprint('authors', __name__)

# POST /authors - Create a new author
@author_bp.route('', methods=['POST'])
def create_author():
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data or 'name' not in data:
            return jsonify({'error': 'Name is required'}), 400
        
        # Check if author with same name already exists
        existing_author = Author.query.filter_by(name=data['name']).first()
        if existing_author:
            return jsonify({'error': 'Author with this name already exists'}), 409
        
        new_author = Author(
            name=data['name'],
            email=data.get('email'),
            bio=data.get('bio')
        )
        
        db.session.add(new_author)
        db.session.commit()
        
        return author_schema.jsonify(new_author), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# GET /authors - Get all authors
@author_bp.route('', methods=['GET'])
def get_authors():
    try:
        all_authors = Author.query.all()
        return authors_schema.jsonify(all_authors), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# GET /authors/<id> - Get author by ID    
@author_bp.route('/<int:id>', methods=['GET'])
def get_author(id):
    try:
        author = Author.query.get(id)
        
        if not author:
            return jsonify({'error': 'Author not found'}), 404
            
        return author_schema.jsonify(author), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# PUT /authors/<id> - Update author by ID
@author_bp.route('/<int:id>', methods=['PUT'])
def update_author(id):
    try:
        author = Author.query.get(id)
        
        if not author:
            return jsonify({'error': 'Author not found'}), 404
        
        data = request.get_json()
        
        # Validate required fields
        if not data or 'name' not in data:
            return jsonify({'error': 'Name is required'}), 400
        
        # Check if another author already has this name
        existing_author = Author.query.filter_by(name=data['name']).filter(Author.id != id).first()
        if existing_author:
            return jsonify({'error': 'Another author with this name already exists'}), 409
        
        # Update author fields
        author.name = data['name']
        author.email = data.get('email', author.email)
        author.bio = data.get('bio', author.bio)
        
        db.session.commit()
        
        return author_schema.jsonify(author), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# DELETE /authors/<id> - Delete author by ID
@author_bp.route('/<int:id>', methods=['DELETE'])
def delete_author(id):
    try:
        author = Author.query.get(id)
        
        if not author:
            return jsonify({'error': 'Author not found'}), 404
        
        db.session.delete(author)
        db.session.commit()
        
        return jsonify({'message': 'Author deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
########################################################################################################################
#######################################################END ROUTES#######################################################
########################################################################################################################
# Register blueprints
app.register_blueprint(author_bp, url_prefix='/authors')

# Create tables
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)

