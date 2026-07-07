from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def delete_equipment_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Equipment)
    query = query.filter(and_(models.Equipment.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        equipment_deleted = record_to_delete.to_dict()
    else:
        equipment_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"equipment_deleted": equipment_deleted},
    }
    return res


async def delete_purchase_orders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PurchaseOrders)
    query = query.filter(and_(models.PurchaseOrders.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        purchase_orders_deleted = record_to_delete.to_dict()
    else:
        purchase_orders_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"purchase_orders_deleted": purchase_orders_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """AGqKBOW4AapCoj0JwAbdie_akIMwiyHA8ZsHtcDDeFc=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """AGqKBOW4AapCoj0JwAbdie_akIMwiyHA8ZsHtcDDeFc="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_equipment_part_compat(
    request: Request,
    db: Session,
):

    query = db.query(models.EquipmentPartCompat)

    equipment_part_compat_all = query.all()
    equipment_part_compat_all = (
        [new_data.to_dict() for new_data in equipment_part_compat_all]
        if equipment_part_compat_all
        else equipment_part_compat_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"equipment_part_compat_all": equipment_part_compat_all},
    }
    return res


async def get_equipment_part_compat_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EquipmentPartCompat)
    query = query.filter(and_(models.EquipmentPartCompat.id == id))

    equipment_part_compat_one = query.first()

    equipment_part_compat_one = (
        (
            equipment_part_compat_one.to_dict()
            if hasattr(equipment_part_compat_one, "to_dict")
            else vars(equipment_part_compat_one)
        )
        if equipment_part_compat_one
        else equipment_part_compat_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"equipment_part_compat_one": equipment_part_compat_one},
    }
    return res


async def get_spare_parts(
    request: Request,
    db: Session,
):

    query = db.query(models.SpareParts)

    spare_parts_all = query.all()
    spare_parts_all = (
        [new_data.to_dict() for new_data in spare_parts_all]
        if spare_parts_all
        else spare_parts_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"spare_parts_all": spare_parts_all},
    }
    return res


async def get_equipment(
    request: Request,
    db: Session,
):

    query = db.query(models.Equipment)

    equipment_all = query.all()
    equipment_all = (
        [new_data.to_dict() for new_data in equipment_all]
        if equipment_all
        else equipment_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"equipment_all": equipment_all},
    }
    return res


async def get_equipment_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Equipment)
    query = query.filter(and_(models.Equipment.id == id))

    equipment_one = query.first()

    equipment_one = (
        (
            equipment_one.to_dict()
            if hasattr(equipment_one, "to_dict")
            else vars(equipment_one)
        )
        if equipment_one
        else equipment_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"equipment_one": equipment_one},
    }
    return res


async def post_equipment(
    request: Request,
    db: Session,
    raw_data: schemas.PostEquipment,
):
    name: str = raw_data.name
    serial_number: str = raw_data.serial_number
    location: str = raw_data.location
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "name": name,
        "location": location,
        "created_at_dt": created_at_dt,
        "serial_number": serial_number,
        "updated_at_dt": updated_at_dt,
    }
    new_equipment = models.Equipment(**record_to_be_added)
    db.add(new_equipment)
    db.commit()
    db.refresh(new_equipment)
    equipment_inserted_record = new_equipment.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"equipment_inserted_record": equipment_inserted_record},
    }
    return res


async def put_equipment_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEquipmentId,
):
    id: str = raw_data.id
    name: str = raw_data.name
    serial_number: str = raw_data.serial_number
    location: str = raw_data.location
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Equipment)
    query = query.filter(and_(models.Equipment.id == id))
    equipment_edited_record = query.first()

    if equipment_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "location": location,
            "created_at_dt": created_at_dt,
            "serial_number": serial_number,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(equipment_edited_record, key, value)

        db.commit()

        db.refresh(equipment_edited_record)

        equipment_edited_record = (
            equipment_edited_record.to_dict()
            if hasattr(equipment_edited_record, "to_dict")
            else vars(equipment_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"equipment_edited_record": equipment_edited_record},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_inventory_transactions(
    request: Request,
    db: Session,
):

    query = db.query(models.InventoryTransactions)

    inventory_transactions_all = query.all()
    inventory_transactions_all = (
        [new_data.to_dict() for new_data in inventory_transactions_all]
        if inventory_transactions_all
        else inventory_transactions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"inventory_transactions_all": inventory_transactions_all},
    }
    return res


async def get_purchase_orders(
    request: Request,
    db: Session,
):

    query = db.query(models.PurchaseOrders)

    purchase_orders_all = query.all()
    purchase_orders_all = (
        [new_data.to_dict() for new_data in purchase_orders_all]
        if purchase_orders_all
        else purchase_orders_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"purchase_orders_all": purchase_orders_all},
    }
    return res


async def get_part_requests(
    request: Request,
    db: Session,
):

    query = db.query(models.PartRequests)

    part_requests_all = query.all()
    part_requests_all = (
        [new_data.to_dict() for new_data in part_requests_all]
        if part_requests_all
        else part_requests_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"part_requests_all": part_requests_all},
    }
    return res


async def get_part_requests_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PartRequests)
    query = query.filter(and_(models.PartRequests.id == id))

    part_requests_one = query.first()

    part_requests_one = (
        (
            part_requests_one.to_dict()
            if hasattr(part_requests_one, "to_dict")
            else vars(part_requests_one)
        )
        if part_requests_one
        else part_requests_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"part_requests_one": part_requests_one},
    }
    return res


async def post_part_requests(
    request: Request,
    db: Session,
    raw_data: schemas.PostPartRequests,
):
    spare_part_id: Union[int, float] = raw_data.spare_part_id
    requested_by_user_id: Union[int, float] = raw_data.requested_by_user_id
    status: str = raw_data.status
    quantity_requested: Union[int, float] = raw_data.quantity_requested
    job_reference: str = raw_data.job_reference
    request_date_dt: str = convert_to_datetime(raw_data.request_date_dt)
    issued_date_dt: str = convert_to_datetime(raw_data.issued_date_dt)
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "notes": notes,
        "status": status,
        "created_at_dt": created_at_dt,
        "job_reference": job_reference,
        "spare_part_id": spare_part_id,
        "updated_at_dt": updated_at_dt,
        "issued_date_dt": issued_date_dt,
        "request_date_dt": request_date_dt,
        "quantity_requested": quantity_requested,
        "requested_by_user_id": requested_by_user_id,
    }
    new_part_requests = models.PartRequests(**record_to_be_added)
    db.add(new_part_requests)
    db.commit()
    db.refresh(new_part_requests)
    part_requests_inserted_record = new_part_requests.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"part_requests_inserted_record": part_requests_inserted_record},
    }
    return res


async def get_suppliers(
    request: Request,
    db: Session,
):

    query = db.query(models.Suppliers)

    suppliers_all = query.all()
    suppliers_all = (
        [new_data.to_dict() for new_data in suppliers_all]
        if suppliers_all
        else suppliers_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"suppliers_all": suppliers_all},
    }
    return res


async def get_suppliers_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Suppliers)
    query = query.filter(and_(models.Suppliers.id == id))

    suppliers_one = query.first()

    suppliers_one = (
        (
            suppliers_one.to_dict()
            if hasattr(suppliers_one, "to_dict")
            else vars(suppliers_one)
        )
        if suppliers_one
        else suppliers_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"suppliers_one": suppliers_one},
    }
    return res


async def post_suppliers(
    request: Request,
    db: Session,
    raw_data: schemas.PostSuppliers,
):
    name: str = raw_data.name
    contact_person: str = raw_data.contact_person
    contact_email: str = raw_data.contact_email
    phone: str = raw_data.phone
    lead_time_days: Union[int, float] = raw_data.lead_time_days
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "name": name,
        "phone": phone,
        "contact_email": contact_email,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "contact_person": contact_person,
        "lead_time_days": lead_time_days,
    }
    new_suppliers = models.Suppliers(**record_to_be_added)
    db.add(new_suppliers)
    db.commit()
    db.refresh(new_suppliers)
    suppliers_inserted_record = new_suppliers.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"suppliers_inserted_record": suppliers_inserted_record},
    }
    return res


async def post_equipment_part_compat(
    request: Request,
    db: Session,
    raw_data: schemas.PostEquipmentPartCompat,
):
    equipment_id: Union[int, float] = raw_data.equipment_id
    spare_part_id: Union[int, float] = raw_data.spare_part_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "equipment_id": equipment_id,
        "created_at_dt": created_at_dt,
        "spare_part_id": spare_part_id,
    }
    new_equipment_part_compat = models.EquipmentPartCompat(**record_to_be_added)
    db.add(new_equipment_part_compat)
    db.commit()
    db.refresh(new_equipment_part_compat)
    equipment_part_compat_inserted_record = new_equipment_part_compat.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "equipment_part_compat_inserted_record": equipment_part_compat_inserted_record
        },
    }
    return res


async def put_equipment_part_compat_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEquipmentPartCompatId,
):
    id: str = raw_data.id
    equipment_id: Union[int, float] = raw_data.equipment_id
    spare_part_id: Union[int, float] = raw_data.spare_part_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.EquipmentPartCompat)
    query = query.filter(and_(models.EquipmentPartCompat.id == id))
    equipment_part_compat_edited_record = query.first()

    if equipment_part_compat_edited_record:
        for key, value in {
            "id": id,
            "equipment_id": equipment_id,
            "created_at_dt": created_at_dt,
            "spare_part_id": spare_part_id,
        }.items():
            setattr(equipment_part_compat_edited_record, key, value)

        db.commit()

        db.refresh(equipment_part_compat_edited_record)

        equipment_part_compat_edited_record = (
            equipment_part_compat_edited_record.to_dict()
            if hasattr(equipment_part_compat_edited_record, "to_dict")
            else vars(equipment_part_compat_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "equipment_part_compat_edited_record": equipment_part_compat_edited_record
        },
    }
    return res


async def delete_equipment_part_compat_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EquipmentPartCompat)
    query = query.filter(and_(models.EquipmentPartCompat.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        equipment_part_compat_deleted = record_to_delete.to_dict()
    else:
        equipment_part_compat_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"equipment_part_compat_deleted": equipment_part_compat_deleted},
    }
    return res


async def get_spare_parts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SpareParts)
    query = query.filter(and_(models.SpareParts.id == id))

    spare_parts_one = query.first()

    spare_parts_one = (
        (
            spare_parts_one.to_dict()
            if hasattr(spare_parts_one, "to_dict")
            else vars(spare_parts_one)
        )
        if spare_parts_one
        else spare_parts_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"spare_parts_one": spare_parts_one},
    }
    return res


async def post_spare_parts(
    request: Request,
    db: Session,
    raw_data: schemas.PostSpareParts,
):
    name: str = raw_data.name
    sku: str = raw_data.sku
    category: str = raw_data.category
    description: str = raw_data.description
    unit_of_measure: str = raw_data.unit_of_measure
    quantity_on_hand: Union[int, float] = raw_data.quantity_on_hand
    minimum_stock_threshold: Union[int, float] = raw_data.minimum_stock_threshold
    unit_cost: float = raw_data.unit_cost
    location: str = raw_data.location
    supplier_id: Union[int, float] = raw_data.supplier_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "sku": sku,
        "name": name,
        "category": category,
        "location": location,
        "unit_cost": unit_cost,
        "description": description,
        "supplier_id": supplier_id,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "unit_of_measure": unit_of_measure,
        "quantity_on_hand": quantity_on_hand,
        "minimum_stock_threshold": minimum_stock_threshold,
    }
    new_spare_parts = models.SpareParts(**record_to_be_added)
    db.add(new_spare_parts)
    db.commit()
    db.refresh(new_spare_parts)
    spare_parts_inserted_record = new_spare_parts.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"spare_parts_inserted_record": spare_parts_inserted_record},
    }
    return res


async def get_purchase_orders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PurchaseOrders)
    query = query.filter(and_(models.PurchaseOrders.id == id))

    purchase_orders_one = query.first()

    purchase_orders_one = (
        (
            purchase_orders_one.to_dict()
            if hasattr(purchase_orders_one, "to_dict")
            else vars(purchase_orders_one)
        )
        if purchase_orders_one
        else purchase_orders_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"purchase_orders_one": purchase_orders_one},
    }
    return res


async def post_purchase_orders(
    request: Request,
    db: Session,
    raw_data: schemas.PostPurchaseOrders,
):
    supplier_id: Union[int, float] = raw_data.supplier_id
    status: str = raw_data.status
    order_date_dt: str = convert_to_datetime(raw_data.order_date_dt)
    expected_delivery_date_dt: str = convert_to_datetime(
        raw_data.expected_delivery_date_dt
    )
    total_cost: float = raw_data.total_cost
    line_items: str = raw_data.line_items
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "notes": notes,
        "status": status,
        "line_items": line_items,
        "total_cost": total_cost,
        "supplier_id": supplier_id,
        "created_at_dt": created_at_dt,
        "order_date_dt": order_date_dt,
        "updated_at_dt": updated_at_dt,
        "expected_delivery_date_dt": expected_delivery_date_dt,
    }
    new_purchase_orders = models.PurchaseOrders(**record_to_be_added)
    db.add(new_purchase_orders)
    db.commit()
    db.refresh(new_purchase_orders)
    purchase_orders_inserted_record = new_purchase_orders.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"purchase_orders_inserted_record": purchase_orders_inserted_record},
    }
    return res


async def put_purchase_orders_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutPurchaseOrdersId,
):
    id: str = raw_data.id
    supplier_id: Union[int, float] = raw_data.supplier_id
    status: str = raw_data.status
    order_date_dt: str = convert_to_datetime(raw_data.order_date_dt)
    expected_delivery_date_dt: str = convert_to_datetime(
        raw_data.expected_delivery_date_dt
    )
    total_cost: float = raw_data.total_cost
    line_items: str = raw_data.line_items
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.PurchaseOrders)
    query = query.filter(and_(models.PurchaseOrders.id == id))
    purchase_orders_edited_record = query.first()

    if purchase_orders_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "status": status,
            "line_items": line_items,
            "total_cost": total_cost,
            "supplier_id": supplier_id,
            "created_at_dt": created_at_dt,
            "order_date_dt": order_date_dt,
            "updated_at_dt": updated_at_dt,
            "expected_delivery_date_dt": expected_delivery_date_dt,
        }.items():
            setattr(purchase_orders_edited_record, key, value)

        db.commit()

        db.refresh(purchase_orders_edited_record)

        purchase_orders_edited_record = (
            purchase_orders_edited_record.to_dict()
            if hasattr(purchase_orders_edited_record, "to_dict")
            else vars(purchase_orders_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"purchase_orders_edited_record": purchase_orders_edited_record},
    }
    return res


async def get_inventory_transactions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.InventoryTransactions)
    query = query.filter(and_(models.InventoryTransactions.id == id))

    inventory_transactions_one = query.first()

    inventory_transactions_one = (
        (
            inventory_transactions_one.to_dict()
            if hasattr(inventory_transactions_one, "to_dict")
            else vars(inventory_transactions_one)
        )
        if inventory_transactions_one
        else inventory_transactions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"inventory_transactions_one": inventory_transactions_one},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def post_inventory_transactions(
    request: Request,
    db: Session,
    raw_data: schemas.PostInventoryTransactions,
):
    spare_part_id: Union[int, float] = raw_data.spare_part_id
    transaction_type: str = raw_data.transaction_type
    quantity_change: Union[int, float] = raw_data.quantity_change
    reference_id: Union[int, float] = raw_data.reference_id
    reference_type: str = raw_data.reference_type
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "notes": notes,
        "reference_id": reference_id,
        "created_at_dt": created_at_dt,
        "spare_part_id": spare_part_id,
        "reference_type": reference_type,
        "quantity_change": quantity_change,
        "transaction_type": transaction_type,
    }
    new_inventory_transactions = models.InventoryTransactions(**record_to_be_added)
    db.add(new_inventory_transactions)
    db.commit()
    db.refresh(new_inventory_transactions)
    inventory_transactions_inserted_record = new_inventory_transactions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "inventory_transactions_inserted_record": inventory_transactions_inserted_record
        },
    }
    return res


async def put_inventory_transactions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutInventoryTransactionsId,
):
    id: str = raw_data.id
    spare_part_id: Union[int, float] = raw_data.spare_part_id
    transaction_type: str = raw_data.transaction_type
    quantity_change: Union[int, float] = raw_data.quantity_change
    reference_id: Union[int, float] = raw_data.reference_id
    reference_type: str = raw_data.reference_type
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.InventoryTransactions)
    query = query.filter(and_(models.InventoryTransactions.id == id))
    inventory_transactions_edited_record = query.first()

    if inventory_transactions_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "reference_id": reference_id,
            "created_at_dt": created_at_dt,
            "spare_part_id": spare_part_id,
            "reference_type": reference_type,
            "quantity_change": quantity_change,
            "transaction_type": transaction_type,
        }.items():
            setattr(inventory_transactions_edited_record, key, value)

        db.commit()

        db.refresh(inventory_transactions_edited_record)

        inventory_transactions_edited_record = (
            inventory_transactions_edited_record.to_dict()
            if hasattr(inventory_transactions_edited_record, "to_dict")
            else vars(inventory_transactions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "inventory_transactions_edited_record": inventory_transactions_edited_record
        },
    }
    return res


async def delete_inventory_transactions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.InventoryTransactions)
    query = query.filter(and_(models.InventoryTransactions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        inventory_transactions_deleted = record_to_delete.to_dict()
    else:
        inventory_transactions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"inventory_transactions_deleted": inventory_transactions_deleted},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJiZW5pc2hyYWo1MEBnbWFpbC5jb20iLCAidXNlcl9pZCI6ICI5MmRlY2M3Mjk2ODc0YzdhYmYwN2ZhNjBiMjIzMTI4MSIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICJCZW5pc2giLCAic2lnbnVwX3F1ZXN0aW9uIjogMywgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODM5OTY5OTYsICJleHBpcnlfdGltZSI6IDE3ODM5OTY5OTZ9oqxzih-G_RPB9arpX3zqsqpq5U2_6CbV1J5AccE2saSpQNK-sTkoOB_J33mpo36TffUv3yayIW2eYVep3MKbDA",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_35496419ecd84af49be620b08527ae54",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def put_spare_parts_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSparePartsId,
):
    id: str = raw_data.id
    name: str = raw_data.name
    sku: str = raw_data.sku
    category: str = raw_data.category
    description: str = raw_data.description
    unit_of_measure: str = raw_data.unit_of_measure
    quantity_on_hand: Union[int, float] = raw_data.quantity_on_hand
    minimum_stock_threshold: Union[int, float] = raw_data.minimum_stock_threshold
    unit_cost: float = raw_data.unit_cost
    location: str = raw_data.location
    supplier_id: Union[int, float] = raw_data.supplier_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.SpareParts)
    query = query.filter(and_(models.SpareParts.id == id))
    spare_parts_edited_record = query.first()

    if spare_parts_edited_record:
        for key, value in {
            "id": id,
            "sku": sku,
            "name": name,
            "category": category,
            "location": location,
            "unit_cost": unit_cost,
            "description": description,
            "supplier_id": supplier_id,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "unit_of_measure": unit_of_measure,
            "quantity_on_hand": quantity_on_hand,
            "minimum_stock_threshold": minimum_stock_threshold,
        }.items():
            setattr(spare_parts_edited_record, key, value)

        db.commit()

        db.refresh(spare_parts_edited_record)

        spare_parts_edited_record = (
            spare_parts_edited_record.to_dict()
            if hasattr(spare_parts_edited_record, "to_dict")
            else vars(spare_parts_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"spare_parts_edited_record": spare_parts_edited_record},
    }
    return res


async def delete_spare_parts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SpareParts)
    query = query.filter(and_(models.SpareParts.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        spare_parts_deleted = record_to_delete.to_dict()
    else:
        spare_parts_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"spare_parts_deleted": spare_parts_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """AGqKBOW4AapCoj0JwAbdie_akIMwiyHA8ZsHtcDDeFc="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def put_part_requests_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutPartRequestsId,
):
    id: str = raw_data.id
    spare_part_id: Union[int, float] = raw_data.spare_part_id
    requested_by_user_id: Union[int, float] = raw_data.requested_by_user_id
    status: str = raw_data.status
    quantity_requested: Union[int, float] = raw_data.quantity_requested
    job_reference: str = raw_data.job_reference
    request_date_dt: str = convert_to_datetime(raw_data.request_date_dt)
    issued_date_dt: str = convert_to_datetime(raw_data.issued_date_dt)
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.PartRequests)
    query = query.filter(and_(models.PartRequests.id == id))
    part_requests_edited_record = query.first()

    if part_requests_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "status": status,
            "created_at_dt": created_at_dt,
            "job_reference": job_reference,
            "spare_part_id": spare_part_id,
            "updated_at_dt": updated_at_dt,
            "issued_date_dt": issued_date_dt,
            "request_date_dt": request_date_dt,
            "quantity_requested": quantity_requested,
            "requested_by_user_id": requested_by_user_id,
        }.items():
            setattr(part_requests_edited_record, key, value)

        db.commit()

        db.refresh(part_requests_edited_record)

        part_requests_edited_record = (
            part_requests_edited_record.to_dict()
            if hasattr(part_requests_edited_record, "to_dict")
            else vars(part_requests_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"part_requests_edited_record": part_requests_edited_record},
    }
    return res


async def delete_part_requests_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PartRequests)
    query = query.filter(and_(models.PartRequests.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        part_requests_deleted = record_to_delete.to_dict()
    else:
        part_requests_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"part_requests_deleted": part_requests_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def put_suppliers_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSuppliersId,
):
    id: str = raw_data.id
    name: str = raw_data.name
    contact_person: str = raw_data.contact_person
    contact_email: str = raw_data.contact_email
    phone: str = raw_data.phone
    lead_time_days: Union[int, float] = raw_data.lead_time_days
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Suppliers)
    query = query.filter(and_(models.Suppliers.id == id))
    suppliers_edited_record = query.first()

    if suppliers_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "phone": phone,
            "contact_email": contact_email,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "contact_person": contact_person,
            "lead_time_days": lead_time_days,
        }.items():
            setattr(suppliers_edited_record, key, value)

        db.commit()

        db.refresh(suppliers_edited_record)

        suppliers_edited_record = (
            suppliers_edited_record.to_dict()
            if hasattr(suppliers_edited_record, "to_dict")
            else vars(suppliers_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"suppliers_edited_record": suppliers_edited_record},
    }
    return res


async def delete_suppliers_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Suppliers)
    query = query.filter(and_(models.Suppliers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        suppliers_deleted = record_to_delete.to_dict()
    else:
        suppliers_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"suppliers_deleted": suppliers_deleted},
    }
    return res
