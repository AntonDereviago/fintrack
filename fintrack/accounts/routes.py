from flask import Blueprint, request, current_app
from flask import Flask
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from sqlalchemy import select
from fintrack.models import User, Account 

from flask_jwt_extended import jwt_required, get_jwt_identity

accounts = Blueprint("accounts", __name__, url_prefix="/api/accounts")

@accounts.get('')
@jwt_required()
def get_acc():
    user_id = int(get_jwt_identity()) 
    engine = current_app.extensions["sqlalchemy_engine"]
    with Session(engine) as session:
        stmt = select(Account).where(Account.user_id == user_id)
        accounts_list = session.scalars(stmt).all()
        result = [{"id": accounts.id, 'name': accounts.name, 'opening_balance': str(accounts.opening_balance)} for accounts in accounts_list]
        return {
            'accounts': result
        }, 200

@accounts.post('')
@jwt_required()
def create_account():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
            return {"error": "Invalid JSON body"}, 400

    name = data.get('name')
    opening_balance = data.get('opening_balance', '0')
        
    if (
        not isinstance(name,str)
        or not name.strip()
        or not isinstance(opening_balance,str)
        or not opening_balance.strip()
        ):
            return {"error": "Name and opening_balance are required"}, 400

    try:
        opening_balance = Decimal(opening_balance)
    except InvalidOperation:
        return {"error": "Invalid opening balance"}, 400

    if (
    not opening_balance.is_finite()
    or opening_balance < 0
    or opening_balance.as_tuple().exponent < -2
    or opening_balance > Decimal("9999999999999999.99")
):
        return {"error": "Invalid opening balance"}, 400 
    

    name = name.strip()

    if len(name) > 100 or "\x00" in name:
        return {
            'error': 'Invalid account name'
        }, 400

    account = Account(
        user_id=user_id,
        name=name,
        opening_balance=opening_balance
    )

    engine = current_app.extensions["sqlalchemy_engine"]

    with Session(engine, expire_on_commit=False) as session:
        try:
            session.add(account)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            error_code = exc.orig.sqlstate
            constraint_name = exc.orig.diag.constraint_name
            if error_code == '23505' and constraint_name == 'uq_accounts_user_name':
                return {'error': 'Account already registered'}, 409
            raise
    return {
        "id": account.id,
        "name": account.name,
        "opening_balance": format(account.opening_balance, ".2f")
    }, 201

@accounts.get('/<int:account_id>')
@jwt_required()
def get_account(account_id):
    user_id = int(get_jwt_identity())
    engine = current_app.extensions["sqlalchemy_engine"]

    with Session(engine, expire_on_commit=False) as session:
        stmt = select(Account).where(
            Account.id == account_id,
            Account.user_id == user_id
        )
        account = session.scalar(stmt)
        if account is None:
            return {"error": "Account not found"}, 404

    return {
    "id": account.id,
    "name": account.name,
    "opening_balance": format(account.opening_balance, ".2f")
}
    
             
            
             
        