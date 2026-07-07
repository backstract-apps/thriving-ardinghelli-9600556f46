from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Equipment(BaseModel):
    name: str
    serial_number: Optional[str]=None
    location: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadEquipment(BaseModel):
    name: str
    serial_number: Optional[str]=None
    location: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class EquipmentPartCompat(BaseModel):
    equipment_id: Optional[Union[int, float]]=None
    spare_part_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadEquipmentPartCompat(BaseModel):
    equipment_id: Optional[Union[int, float]]=None
    spare_part_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class InventoryTransactions(BaseModel):
    spare_part_id: Optional[Union[int, float]]=None
    transaction_type: str
    quantity_change: int
    reference_id: Optional[Union[int, float]]=None
    reference_type: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadInventoryTransactions(BaseModel):
    spare_part_id: Optional[Union[int, float]]=None
    transaction_type: str
    quantity_change: int
    reference_id: Optional[Union[int, float]]=None
    reference_type: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class PartRequests(BaseModel):
    spare_part_id: Optional[Union[int, float]]=None
    requested_by_user_id: Optional[Union[int, float]]=None
    status: str
    quantity_requested: int
    job_reference: Optional[str]=None
    request_date_dt: Optional[Any]=None
    issued_date_dt: Optional[Any]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadPartRequests(BaseModel):
    spare_part_id: Optional[Union[int, float]]=None
    requested_by_user_id: Optional[Union[int, float]]=None
    status: str
    quantity_requested: int
    job_reference: Optional[str]=None
    request_date_dt: Optional[Any]=None
    issued_date_dt: Optional[Any]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class PurchaseOrders(BaseModel):
    supplier_id: Optional[Union[int, float]]=None
    status: str
    order_date_dt: Optional[Any]=None
    expected_delivery_date_dt: Optional[Any]=None
    total_cost: Optional[float]=None
    line_items: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadPurchaseOrders(BaseModel):
    supplier_id: Optional[Union[int, float]]=None
    status: str
    order_date_dt: Optional[Any]=None
    expected_delivery_date_dt: Optional[Any]=None
    total_cost: Optional[float]=None
    line_items: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class SpareParts(BaseModel):
    name: str
    sku: str
    category: Optional[str]=None
    description: Optional[str]=None
    unit_of_measure: Optional[str]=None
    quantity_on_hand: int
    minimum_stock_threshold: Optional[Union[int, float]]=None
    unit_cost: Optional[float]=None
    location: Optional[str]=None
    supplier_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadSpareParts(BaseModel):
    name: str
    sku: str
    category: Optional[str]=None
    description: Optional[str]=None
    unit_of_measure: Optional[str]=None
    quantity_on_hand: int
    minimum_stock_threshold: Optional[Union[int, float]]=None
    unit_cost: Optional[float]=None
    location: Optional[str]=None
    supplier_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Suppliers(BaseModel):
    name: str
    contact_person: Optional[str]=None
    contact_email: Optional[str]=None
    phone: Optional[str]=None
    lead_time_days: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadSuppliers(BaseModel):
    name: str
    contact_person: Optional[str]=None
    contact_email: Optional[str]=None
    phone: Optional[str]=None
    lead_time_days: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostEquipment(BaseModel):
    name: str = Field(..., max_length=150)
    serial_number: Optional[str]=None
    location: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutEquipmentId(BaseModel):
    id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=150)
    serial_number: Optional[str]=None
    location: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPartRequests(BaseModel):
    spare_part_id: Optional[int]=None
    requested_by_user_id: Optional[int]=None
    status: str = Field(..., max_length=20)
    quantity_requested: int = Field(...)
    job_reference: Optional[str]=None
    request_date_dt: Optional[str]=None
    issued_date_dt: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostSuppliers(BaseModel):
    name: str = Field(..., max_length=100)
    contact_person: Optional[str]=None
    contact_email: Optional[str]=None
    phone: Optional[str]=None
    lead_time_days: Optional[int]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostEquipmentPartCompat(BaseModel):
    equipment_id: Optional[int]=None
    spare_part_id: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutEquipmentPartCompatId(BaseModel):
    id: str = Field(..., max_length=100)
    equipment_id: Optional[int]=None
    spare_part_id: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostSpareParts(BaseModel):
    name: str = Field(..., max_length=150)
    sku: str = Field(..., max_length=50)
    category: Optional[str]=None
    description: Optional[str]=None
    unit_of_measure: Optional[str]=None
    quantity_on_hand: int = Field(...)
    minimum_stock_threshold: Optional[int]=None
    unit_cost: Optional[Any]=None
    location: Optional[str]=None
    supplier_id: Optional[int]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPurchaseOrders(BaseModel):
    supplier_id: Optional[int]=None
    status: str = Field(..., max_length=20)
    order_date_dt: Optional[str]=None
    expected_delivery_date_dt: Optional[str]=None
    total_cost: Optional[Any]=None
    line_items: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutPurchaseOrdersId(BaseModel):
    id: str = Field(..., max_length=100)
    supplier_id: Optional[int]=None
    status: str = Field(..., max_length=20)
    order_date_dt: Optional[str]=None
    expected_delivery_date_dt: Optional[str]=None
    total_cost: Optional[Any]=None
    line_items: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostInventoryTransactions(BaseModel):
    spare_part_id: Optional[int]=None
    transaction_type: str = Field(..., max_length=20)
    quantity_change: int = Field(...)
    reference_id: Optional[int]=None
    reference_type: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutInventoryTransactionsId(BaseModel):
    id: str = Field(..., max_length=100)
    spare_part_id: Optional[Union[int, float]]=None
    transaction_type: str = Field(..., max_length=20)
    quantity_change: Union[int, float] = Field(...)
    reference_id: Optional[Union[int, float]]=None
    reference_type: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutSparePartsId(BaseModel):
    id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=150)
    sku: str = Field(..., max_length=50)
    category: Optional[str]=None
    description: Optional[str]=None
    unit_of_measure: Optional[str]=None
    quantity_on_hand: Union[int, float] = Field(...)
    minimum_stock_threshold: Optional[Union[int, float]]=None
    unit_cost: Optional[Any]=None
    location: Optional[str]=None
    supplier_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutPartRequestsId(BaseModel):
    id: str = Field(..., max_length=100)
    spare_part_id: Optional[int]=None
    requested_by_user_id: Optional[int]=None
    status: str = Field(..., max_length=20)
    quantity_requested: int = Field(...)
    job_reference: Optional[str]=None
    request_date_dt: Optional[str]=None
    issued_date_dt: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutSuppliersId(BaseModel):
    id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=100)
    contact_person: Optional[str]=None
    contact_email: Optional[str]=None
    phone: Optional[str]=None
    lead_time_days: Optional[int]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class DeleteEquipmentIdQueryParams(BaseModel):
    """Query parameter validation for delete_equipment_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePurchaseOrdersIdQueryParams(BaseModel):
    """Query parameter validation for delete_purchase_orders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetEquipmentPartCompatIdQueryParams(BaseModel):
    """Query parameter validation for get_equipment_part_compat_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetEquipmentIdQueryParams(BaseModel):
    """Query parameter validation for get_equipment_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetPartRequestsIdQueryParams(BaseModel):
    """Query parameter validation for get_part_requests_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSuppliersIdQueryParams(BaseModel):
    """Query parameter validation for get_suppliers_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEquipmentPartCompatIdQueryParams(BaseModel):
    """Query parameter validation for delete_equipment_part_compat_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSparePartsIdQueryParams(BaseModel):
    """Query parameter validation for get_spare_parts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetPurchaseOrdersIdQueryParams(BaseModel):
    """Query parameter validation for get_purchase_orders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetInventoryTransactionsIdQueryParams(BaseModel):
    """Query parameter validation for get_inventory_transactions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteInventoryTransactionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_inventory_transactions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSparePartsIdQueryParams(BaseModel):
    """Query parameter validation for delete_spare_parts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePartRequestsIdQueryParams(BaseModel):
    """Query parameter validation for delete_part_requests_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSuppliersIdQueryParams(BaseModel):
    """Query parameter validation for delete_suppliers_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
