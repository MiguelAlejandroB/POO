from http import HTTPStatus
from typing import Optional, Dict, Any


class PaymentBaseException(Exception):
    """Excepción base para el módulo de pagos"""
    
    def __init__(self, message: str, status_code: HTTPStatus = HTTPStatus.INTERNAL_SERVER_ERROR, 
                 details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)
    
    def to_response(self) -> tuple:
        """Convierte la excepción en una respuesta HTTP"""
        response = {
            'status': False,
            'message': self.message
        }
        if self.details:
            response['details'] = self.details
        return response, self.status_code


class EntityNotFoundException(PaymentBaseException):
    """Excepción cuando no se encuentra una entidad"""
    
    def __init__(self, entity_type: str, identifier: Any):
        message = f"No se encontró {entity_type}: {identifier}"
        super().__init__(message, HTTPStatus.NOT_FOUND, 
                        {'entity_type': entity_type, 'identifier': identifier})


class EntityAlreadyExistsException(PaymentBaseException):
    """Excepción cuando una entidad ya existe"""
    
    def __init__(self, entity_type: str, identifier: Any):
        message = f"Ya existe {entity_type}: {identifier}"
        super().__init__(message, HTTPStatus.BAD_REQUEST,
                        {'entity_type': entity_type, 'identifier': identifier})


class ValidationException(PaymentBaseException):
    """Excepción para errores de validación"""
    
    def __init__(self, message: str, field: Optional[str] = None, value: Any = None):
        details = {}
        if field:
            details['field'] = field
        if value is not None:
            details['value'] = value
        super().__init__(message, HTTPStatus.BAD_REQUEST, details)


class RequiredFieldException(ValidationException):
    """Excepción cuando falta un campo requerido"""
    
    def __init__(self, field: str):
        message = f"El campo '{field}' es requerido"
        super().__init__(message, field)


class InvalidFieldValueException(ValidationException):
    """Excepción cuando el valor de un campo es inválido"""
    
    def __init__(self, field: str, value: Any, expected: str):
        message = f"Valor inválido para '{field}': se esperaba {expected}"
        super().__init__(message, field, value)


class RelationshipException(PaymentBaseException):
    """Excepción para errores en relaciones entre entidades"""
    
    def __init__(self, message: str, payment_id: Optional[int] = None, 
                 tier_id: Optional[int] = None, item_id: Optional[int] = None):
        details = {}
        if payment_id:
            details['payment_id'] = payment_id
        if tier_id:
            details['tier_id'] = tier_id
        if item_id:
            details['item_id'] = item_id
        super().__init__(message, HTTPStatus.BAD_REQUEST, details)


class RelationshipNotFoundException(RelationshipException):
    """Excepción cuando no se encuentra una relación"""
    
    def __init__(self, payment_id: Optional[int] = None, 
                 tier_id: Optional[int] = None, item_id: Optional[int] = None):
        parts = []
        if payment_id:
            parts.append(f"payment {payment_id}")
        if tier_id:
            parts.append(f"tier {tier_id}")
        if item_id:
            parts.append(f"item {item_id}")
        
        message = f"No se encontraron relaciones para: {', '.join(parts)}"
        super().__init__(message, payment_id, tier_id, item_id)


class RepositoryException(PaymentBaseException):
    """Excepción para errores en la capa de repositorio"""
    
    def __init__(self, operation: str, entity_type: str, original_error: Exception):
        message = f"Error al {operation} {entity_type}: {str(original_error)}"
        super().__init__(message, HTTPStatus.INTERNAL_SERVER_ERROR,
                        {'operation': operation, 'entity_type': entity_type, 
                         'original_error': str(original_error)})


class TransactionException(PaymentBaseException):
    """Excepción para errores en transacciones de base de datos"""
    
    def __init__(self, operation: str, original_error: Exception):
        message = f"Error en transacción durante {operation}: {str(original_error)}"
        super().__init__(message, HTTPStatus.INTERNAL_SERVER_ERROR,
                        {'operation': operation, 'original_error': str(original_error)})