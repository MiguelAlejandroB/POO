from typing import Dict, List, Optional, Any
from ..exceptions import (
    RequiredFieldException,
    InvalidFieldValueException,
    ValidationException
)


class BaseValidator:
    """Clase base para validadores - Cumple con SRP"""
    
    @staticmethod
    def validate_required_field(data: Dict, field: str) -> Any:
        """Valida que un campo requerido esté presente y no vacío"""
        value = data.get(field)
        
        if value is None:
            raise RequiredFieldException(field)
        
        if isinstance(value, str) and not value.strip():
            raise RequiredFieldException(field)
        
        if isinstance(value, (list, dict)) and not value:
            raise RequiredFieldException(field)
        
        return value
    
    @staticmethod
    def validate_positive_integer(value: Any, field: str) -> int:
        """Valida que un valor sea un entero positivo"""
        if not isinstance(value, int):
            raise InvalidFieldValueException(field, value, "entero")
        
        if value <= 0:
            raise InvalidFieldValueException(field, value, "entero positivo")
        
        return value
    
    @staticmethod
    def validate_string_field(value: Any, field: str, min_length: int = 1) -> str:
        """Valida que un valor sea una cadena válida"""
        if not isinstance(value, str):
            raise InvalidFieldValueException(field, value, "cadena de texto")
        
        clean_value = value.strip()
        
        if len(clean_value) < min_length:
            raise InvalidFieldValueException(
                field, value, f"cadena con al menos {min_length} caracteres"
            )
        
        if clean_value == "string":  # Valor por defecto no válido
            raise InvalidFieldValueException(field, value, "valor válido")
        
        return clean_value


class ItemValidator(BaseValidator):
    """Validador específico para Items - Cumple con SRP"""
    
    @classmethod
    def validate_item_creation(cls, data: Dict) -> Dict:
        """Valida datos para crear un item"""
        validated = {}
        
        # Validar nombre
        validated['name'] = cls.validate_string_field(
            cls.validate_required_field(data, 'name'),
            'name'
        )
        
        # Validar pricing
        pricing = cls.validate_required_field(data, 'pricing')
        if not isinstance(pricing, dict):
            raise InvalidFieldValueException('pricing', pricing, "diccionario")
        validated['pricing'] = pricing
        
        return validated
    
    @classmethod
    def validate_item_update(cls, data: Dict) -> Dict:
        """Valida datos para actualizar un item"""
        validated = {}
        
        # ID es requerido
        validated['id'] = cls.validate_positive_integer(
            cls.validate_required_field(data, 'id'),
            'id'
        )
        
        # Nombre es opcional
        if 'name' in data and data['name']:
            validated['name'] = cls.validate_string_field(data['name'], 'name')
        
        # Pricing es opcional
        if 'pricing' in data and data['pricing']:
            if not isinstance(data['pricing'], dict):
                raise InvalidFieldValueException('pricing', data['pricing'], "diccionario")
            validated['pricing'] = data['pricing']
        
        return validated


class TierValidator(BaseValidator):
    """Validador específico para Tiers - Cumple con SRP"""
    
    @classmethod
    def validate_tier_creation(cls, data: Dict) -> Dict:
        """Valida datos para crear un tier"""
        validated = {}
        
        # Validar nombre
        validated['name'] = cls.validate_string_field(
            cls.validate_required_field(data, 'name'),
            'name'
        )
        
        return validated
    
    @classmethod
    def validate_tier_update(cls, data: Dict) -> Dict:
        """Valida datos para actualizar un tier"""
        validated = {}
        
        # ID es requerido
        validated['id'] = cls.validate_positive_integer(
            cls.validate_required_field(data, 'id'),
            'id'
        )
        
        # Nombre es opcional
        if 'name' in data and data['name']:
            validated['name'] = cls.validate_string_field(data['name'], 'name')
        
        return validated


class PaymentValidator(BaseValidator):
    """Validador específico para Payments - Cumple con SRP"""
    
    @classmethod
    def validate_payment_creation(cls, data: Dict) -> Dict:
        """Valida datos para crear un payment"""
        validated = {}
        
        # Validar nombre
        validated['payment_name'] = cls.validate_string_field(
            cls.validate_required_field(data, 'payment_name'),
            'payment_name'
        )
        
        # Validar relationships
        relationships = cls.validate_required_field(data, 'relationships')
        
        if not isinstance(relationships, list):
            raise InvalidFieldValueException('relationships', relationships, "lista")
        
        if not relationships:
            raise ValidationException("Las relaciones no pueden estar vacías")
        
        validated_relationships = []
        for idx, rel in enumerate(relationships):
            validated_rel = cls._validate_relationship(rel, f"relationships[{idx}]")
            validated_relationships.append(validated_rel)
        
        validated['relationships'] = validated_relationships
        
        return validated
    
    @classmethod
    def validate_payment_update(cls, data: Dict) -> Dict:
        """Valida datos para actualizar un payment"""
        validated = {}
        
        # ID es requerido
        validated['id_payment'] = cls.validate_positive_integer(
            cls.validate_required_field(data, 'id_payment'),
            'id_payment'
        )
        
        # Nombre es opcional
        if 'payment_name' in data and data['payment_name']:
            validated['payment_name'] = cls.validate_string_field(
                data['payment_name'], 'payment_name'
            )
        
        # Relationships existentes (opcional)
        if 'relationships' in data and data['relationships']:
            validated_relationships = []
            for idx, rel in enumerate(data['relationships']):
                validated_rel = cls._validate_update_relationship(
                    rel, f"relationships[{idx}]"
                )
                validated_relationships.append(validated_rel)
            validated['relationships'] = validated_relationships
        
        # Nuevas relationships (opcional)
        if 'new_relationships' in data and data['new_relationships']:
            validated_new = []
            for idx, rel in enumerate(data['new_relationships']):
                validated_rel = cls._validate_relationship(
                    rel, f"new_relationships[{idx}]"
                )
                validated_new.append(validated_rel)
            validated['new_relationships'] = validated_new
        
        return validated
    
    @classmethod
    def _validate_relationship(cls, rel: Dict, field_prefix: str) -> Dict:
        """Valida una relación payment-tier-item"""
        if not isinstance(rel, dict):
            raise InvalidFieldValueException(field_prefix, rel, "diccionario")
        
        validated = {}
        
        # Tier ID es requerido
        validated['tier_id'] = cls.validate_positive_integer(
            cls.validate_required_field(rel, 'tier_id'),
            f"{field_prefix}.tier_id"
        )
        
        # Items per tier es requerido
        items = cls.validate_required_field(rel, 'items_per_tier')
        
        if not isinstance(items, list):
            raise InvalidFieldValueException(
                f"{field_prefix}.items_per_tier", items, "lista"
            )
        
        validated_items = []
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                raise InvalidFieldValueException(
                    f"{field_prefix}.items_per_tier[{idx}]", item, "diccionario"
                )
            
            item_id = cls.validate_positive_integer(
                cls.validate_required_field(item, 'item_id'),
                f"{field_prefix}.items_per_tier[{idx}].item_id"
            )
            validated_items.append({'item_id': item_id})
        
        validated['items_per_tier'] = validated_items
        
        return validated
    
    @classmethod
    def _validate_update_relationship(cls, rel: Dict, field_prefix: str) -> Dict:
        """Valida una relación para actualización"""
        validated = cls._validate_relationship(rel, field_prefix)
        
        # Nuevos IDs opcionales
        if 'new_tier_id' in rel and rel['new_tier_id']:
            validated['new_tier_id'] = cls.validate_positive_integer(
                rel['new_tier_id'], f"{field_prefix}.new_tier_id"
            )
        
        # Validar nuevos item IDs si existen
        if 'items_per_tier' in rel:
            for idx, item in enumerate(rel['items_per_tier']):
                if 'new_item_id' in item and item['new_item_id']:
                    validated['items_per_tier'][idx]['new_item_id'] = \
                        cls.validate_positive_integer(
                            item['new_item_id'],
                            f"{field_prefix}.items_per_tier[{idx}].new_item_id"
                        )
        
        return validated


class DeleteValidator(BaseValidator):
    """Validador para operaciones de eliminación - Cumple con SRP"""
    
    @classmethod
    def validate_delete_operation(cls, data: Dict) -> Dict:
        """Valida parámetros para operación de eliminación"""
        id_item = data.get('id_item')
        id_tiers = data.get('id_tiers')
        payment = data.get('payment')
        
        # Al menos uno debe estar presente
        if not any([id_item, id_tiers, payment]):
            raise ValidationException(
                "Debe proporcionar al menos un parámetro: id_item, id_tiers o payment"
            )
        
        # Solo uno puede estar presente
        count = sum([bool(id_item), bool(id_tiers), bool(payment)])
        if count > 1:
            raise ValidationException(
                "Solo se puede proporcionar uno de los parámetros: id_item, id_tiers o payment"
            )
        
        validated = {}
        
        if id_item:
            validated['id_item'] = cls.validate_positive_integer(id_item, 'id_item')
        
        if id_tiers:
            validated['id_tiers'] = cls.validate_positive_integer(id_tiers, 'id_tiers')
        
        if payment:
            validated['payment'] = cls.validate_positive_integer(payment, 'payment')
        
        return validated
    
    @classmethod
    def validate_delete_relations(cls, data: Dict) -> Dict:
        """Valida parámetros para eliminar relaciones"""
        validated = {}
        
        # Payment es opcional
        if data.get('payment'):
            validated['payment'] = cls.validate_positive_integer(data['payment'], 'payment')
        
        # Tier es opcional
        if data.get('id_tiers'):
            validated['id_tiers'] = cls.validate_positive_integer(data['id_tiers'], 'id_tiers')
        
        # Item es opcional
        if data.get('id_item'):
            validated['id_item'] = cls.validate_positive_integer(data['id_item'], 'id_item')
        
        return validated