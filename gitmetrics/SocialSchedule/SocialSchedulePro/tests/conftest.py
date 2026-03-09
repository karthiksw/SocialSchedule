import pytest
from flask import Flask
from database_new import db
import os

@pytest.fixture(scope='session')
def app():
    """Create a Flask app for testing"""
    app = Flask('conftest')
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Initialize the database
    db.init_app(app)
    
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture(scope='function')
def db_session(app):
    """Create a new database session for a test"""
    with app.app_context():
        # Clean up any existing data
        db.drop_all()
        db.create_all()
        
        # Start a transaction
        connection = db.engine.connect()
        transaction = connection.begin()
        
        # Create a session bound to the connection
        session = db.session
        session.begin_nested()
        
        yield session
        
        # Rollback the transaction and clean up
        session.close()
        transaction.rollback()
        connection.close()
        
        # Clean up tables after test
        db.drop_all()
        db.create_all() 