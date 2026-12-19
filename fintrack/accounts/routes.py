from flask import Blueprint, request, current_app
from flask import Flask
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from sqlalchemy import select
from fintrack.models import User, Account, Transaction 

from flask_jwt_extended import jwt_required, get_jwt_identity

accounts = Blueprint("accounts", __name__, url_prefix="/api/accounts")

def calculate_balance(account):
    balance = account.opening_balance

    for transaction in account.transactions:
        if transaction.type == "deposit":
            balance += transaction.amount
        elif transaction.type == "withdrawal":
            balance -= transaction.amount

    return balance

@accounts.get('')
@jwt_required()
def get_acc():
    user_id = int(get_jwt_identity()) 
    engine = current_app.extensions["sqlalchemy_engine"]
    with Session(engine) as session:
        stmt = select(Account).where(Account.user_id == user_id)
        accounts_list = session.scalars(stmt).all()
        result = [{"id": accounts.id, 'name': accounts.name, 'opening_balance': str(accounts.opening_balance), "balance": format(calculate_balance(accounts), ".2f")} for accounts in accounts_list]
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
            "opening_balance": format(account.opening_balance, ".2f"),
            "balance": format(calculate_balance(account), ".2f")
        }

@accounts.patch('/<int:account_id>')
@jwt_required()
def update_account(account_id):
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "Invalid JSON body"}, 400

    if set(data) != {"name"}:
        return {"error": "Only name can be updated"}, 400  

    name = data.get('name')
            
    if (
        not isinstance(name,str)
        or not name.strip()
        ):
            return {"error": "Name required"}, 400
            
    name = name.strip()
    
    if len(name) > 100 or "\x00" in name:
        return {
            'error': 'Invalid account name'
        }, 400

    engine = current_app.extensions["sqlalchemy_engine"]
    
    with Session(engine, expire_on_commit=False) as session:
        stmt = select(Account).where(
            Account.id == account_id,
            Account.user_id == user_id
        )
        account = session.scalar(stmt)
        if account is None:
            return {"error": "Account not found"}, 404
        try:
            account.name = name
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            error_code = exc.orig.sqlstate
            constraint_name = exc.orig.diag.constraint_name
            if error_code == '23505' and constraint_name == 'uq_accounts_user_name':
                return {'error': 'This name already exist, try a new one'}, 409
            raise
    return {
        "id": account.id,
        "name": account.name,
        "opening_balance": format(account.opening_balance, ".2f")
    }, 200

@accounts.delete('/<int:account_id>')
@jwt_required()
def delete_account(account_id):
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
        try: 
            session.delete(account)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            error_code = exc.orig.sqlstate
            constraint_name = exc.orig.diag.constraint_name
            if error_code in ('23503', '23001') and constraint_name == 'transactions_account_id_fkey':
                return {'error': 'Account has transactions'}, 409
            raise
    return '', 204

@accounts.post('/<int:account_id>/deposit')
@jwt_required()
def deposit(account_id):
    user_id = int(get_jwt_identity())

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "Invalid JSON body"}, 400

    amount = data.get('amount')

    if( 
        not isinstance(amount, str)
        or not amount.strip()
    ):
        return {
            'error': 'Amount required'
        }, 400

    try:
        amount = Decimal(amount)
    except InvalidOperation:
        return {"error": "Invalid amount"}, 400

    if (
    not amount.is_finite()
    or amount <= 0
    or amount.as_tuple().exponent < -2
    or amount > Decimal("9999999999999999.99")
    ):
        return {"error": "Invalid amount"}, 400
    
    if set(data) != {"amount"}:
        return {"error": "Only amount can be updated"}, 400 
    
    engine = current_app.extensions["sqlalchemy_engine"]
     
    with Session(engine, expire_on_commit=False) as session:
        stmt = select(Account).where(
            Account.id == account_id,
            Account.user_id == user_id
        ).with_for_update()
        account = session.scalar(stmt)
        if account is None:
            return {"error": "Account not found"}, 404
        transaction = Transaction(
            account_id=account.id,
            type="deposit",
            amount=amount
        ) 
        session.add(transaction)
        session.commit()
    return {
        "id": transaction.id,
        "account_id": transaction.account_id,
        "type": transaction.type,
        "amount": format(transaction.amount, ".2f")
    }, 201

@accounts.post('/<int:account_id>/withdraw')
@jwt_required()
def withdraw(account_id):
    user_id = int(get_jwt_identity())

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "Invalid JSON body"}, 400

    amount = data.get('amount')

    if( 
        not isinstance(amount, str)
        or not amount.strip()
    ):
        return {
            'error': 'Amount required'
        }, 400

    try:
        amount = Decimal(amount)
    except InvalidOperation:
        return {"error": "Invalid amount"}, 400

    if (
    not amount.is_finite()
    or amount <= 0
    or amount.as_tuple().exponent < -2
    or amount > Decimal("9999999999999999.99")
    ):
        return {"error": "Invalid amount"}, 400
    
    if set(data) != {"amount"}:
        return {"error": "Only amount can be updated"}, 400 
    
    engine = current_app.extensions["sqlalchemy_engine"]
     
    with Session(engine, expire_on_commit=False) as session:
        stmt = select(Account).where(
            Account.id == account_id,
            Account.user_id == user_id
        ).with_for_update()
        
        account = session.scalar(stmt)

        if account is None:
            return {"error": "Account not found"}, 404

        balance = calculate_balance(account)

        if amount > balance:
            return {"error": "Insufficient funds"}, 409
        
        transaction = Transaction(
            account_id=account.id,
            type="withdrawal",
            amount=amount
        )

        session.add(transaction)
        session.commit()

    return {
        "id": transaction.id,
        "account_id": transaction.account_id,
        "type": transaction.type,
        "amount": format(transaction.amount, ".2f")
    }, 201