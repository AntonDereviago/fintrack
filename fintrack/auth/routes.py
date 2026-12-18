from flask import Blueprint, request, current_app

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select

from werkzeug.security import generate_password_hash, check_password_hash
from fintrack.models import User

from flask_jwt_extended import create_access_token, create_refresh_token
from flask_jwt_extended import jwt_required, get_jwt_identity


auth = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth.post('/register')
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "Invalid JSON body"}, 400

    email = data.get('email')
    nickname = data.get('nickname')
    password = data.get('password')
    
    if (
         not isinstance(email,str)
         or not email.strip()
         or not isinstance(password,str)
         or not password.strip()
    ):
        return {"error": "Email and password are required"}, 400
    
    email = email.strip() 
    
    if len(email) > 255:
        return {'error': 'Email is too big'}, 400
    
    if ('@' not in email) or (email.count('@') > 1):
        return {'error': 'Email cant exist'}, 400 

    local_part, domain = email.split('@')
    
    if not local_part or not domain:
        return {'error': 'Email cant exist'}, 400

    if any(char.isspace() for char in email):
        return {'error': 'There are spaces in email'}, 400


    if len(password) < 8:
        return {'error': 'Password must be at least 8 characters'}, 400

    
    
    if "nickname" in data:
        if not isinstance(nickname, str):
            return {"error": "Wrong nickname"}, 400

        nickname = nickname.strip()

        if not nickname or len(nickname) > 45:
            return {"error": "Wrong nickname"}, 400
    
           
    password_hash = generate_password_hash(password)
    engine = current_app.extensions["sqlalchemy_engine"]
    user = User(
        email=email,
        nickname=nickname,
        password_hash=password_hash
    )

    with Session(engine, expire_on_commit=False) as session:
        try:
            session.add(user)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            error_code = exc.orig.sqlstate
            constraint_name = exc.orig.diag.constraint_name
            if error_code == '23505' and constraint_name == 'users_email_key':
                return {'error': 'Email already registered'}, 409
            raise
    return {
        'id': user.id, 
        'email': user.email,
        'nickname': user.nickname 
    }, 201


@auth.post('/login')
def login():
    data_login = request.get_json(silent=True)

    if not isinstance(data_login, dict):
        return {"error": "Invalid JSON body"}, 400

    email = data_login.get('email')
    password = data_login.get('password')

    if (
        not isinstance(email,str)
        or not email.strip()
        or not isinstance(password,str)
        or not password.strip()
    ):
        return {"error": "Email and password are required"}, 400


    email = email.strip()

    engine = current_app.extensions["sqlalchemy_engine"]

    with Session(engine, expire_on_commit=False) as session:
        stmt = select(User).where(User.email == email)
        user = session.scalar(stmt)
        if user is None:
            return {'error': 'Invalid email or password'}, 401
        password_check = check_password_hash(user.password_hash, password)
        if not password_check:
            return {'error': 'Invalid email or password'}, 401
        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id)) 
    return {
        "access_token": access_token,
        "refresh_token": refresh_token
    }, 200  

@auth.get('/me')
@jwt_required()
def me():
    user_id = int(get_jwt_identity())
    if not user_id:
        return {'error': 'No user'}, 401
    
    engine = current_app.extensions["sqlalchemy_engine"]

    with Session(engine) as session:
        user = session.get(User, user_id)
        if user is None:
            return {'error': 'No user'}, 401
        return {
            'id': user.id,
            'email': user.email,
            'nickname': user.nickname
        }

@auth.post('/refresh')
@jwt_required(refresh=True)
def refresh():
    user_id = get_jwt_identity()
    access_token = create_access_token(identity=user_id)

    return {
        "access_token": access_token
    }, 200
