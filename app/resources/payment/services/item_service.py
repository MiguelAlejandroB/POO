from typing import Dict, List, Tuple, Optional
from http import HTTPStatus
from app.utils import logger
from ..interfaces import ItemRepositoryInterface
from ..validators import ItemValidator
from ..exceptions import (
    PaymentBaseException,
    EntityNotFoundException,
    EntityAlreadyExistsException
)


class ItemService:
    """
    Servicio de dominio para Items.
    Cumple con SRP: Solo maneja lógica de negocio de Items.
    Cumple con DIP: Depende de abstracciones (interfaces).
    Cumple con OCP: Extensible sin modificación.
    """
    
    def __init__(self, repository: ItemRepositoryInterface):
        """
        Constructor con inyección de dependencias.
        
        Args:
            repository: Implementación de ItemRepositoryInterface
        """
        self._repository = repository
        self._validator = ItemValidator
    
    def create_item(self, data: Dict) -> Tuple[Dict, HTTPStatus]:
        """
        Crea un nuevo item.
        
        Args:
            data: Datos del item a crear
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Validar datos
            validated_data = self._validator.validate_item_creation(data)
            
            # Crear item
            item = self._repository.create(
                name=validated_data['name'],
                pricing=validated_data['pricing']
            )
            
            # Commit de la transacción
            self._repository.commit()
            
            logger.info(f"Item creado exitosamente: {item.name}")
            
            return {
                'status': True,
                'message': 'Item creado exitosamente',
                'data': {
                    'id': item.id,
                    'name': item.name,
                    'pricing': item.pricing
                }
            }, HTTPStatus.CREATED
            
        except (EntityAlreadyExistsException, EntityNotFoundException) as e:
            self._repository.rollback()
            return e.to_response()
        
        except PaymentBaseException as e:
            self._repository.rollback()
            logger.error(f"Error de validación al crear item: {e.message}")
            return e.to_response()
        
        except Exception as e:
            self._repository.rollback()
            logger.error(f"Error inesperado al crear item: {str(e)}")
            return {
                'status': False,
                'message': f"Error al crear item: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def update_item(self, data: Dict) -> Tuple[Dict, HTTPStatus]:
        """
        Actualiza un item existente.
        
        Args:
            data: Datos del item a actualizar
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Validar datos
            validated_data = self._validator.validate_item_update(data)
            
            # Buscar item
            item = self._repository.find_by_id(validated_data['id'])
            
            # Actualizar campos si están presentes
            updated_fields = []
            
            if 'name' in validated_data:
                self._repository.update_name(item, validated_data['name'])
                updated_fields.append('name')
            
            if 'pricing' in validated_data:
                self._repository.update_pricing(item, validated_data['pricing'])
                updated_fields.append('pricing')
            
            # Commit de la transacción
            self._repository.commit()
            
            if not updated_fields:
                return {
                    'status': True,
                    'message': 'No se proporcionaron campos para actualizar'
                }, HTTPStatus.OK
            
            logger.info(f"Item {item.id} actualizado: {', '.join(updated_fields)}")
            
            return {
                'status': True,
                'message': f"Item actualizado exitosamente",
                'data': {
                    'id': item.id,
                    'updated_fields': updated_fields
                }
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            self._repository.rollback()
            return e.to_response()
        
        except PaymentBaseException as e:
            self._repository.rollback()
            logger.error(f"Error de validación al actualizar item: {e.message}")
            return e.to_response()
        
        except Exception as e:
            self._repository.rollback()
            logger.error(f"Error inesperado al actualizar item: {str(e)}")
            return {
                'status': False,
                'message': f"Error al actualizar item: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def get_item_by_id(self, item_id: int) -> Tuple[Dict, HTTPStatus]:
        """
        Obtiene un item por ID.
        
        Args:
            item_id: ID del item
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            item = self._repository.find_by_id(item_id)
            
            return {
                'status': True,
                'message': 'Item encontrado',
                'data': {
                    'id': item.id,
                    'name': item.name,
                    'pricing': item.pricing,
                    'uuid': item.uuid,
                    'created_at': str(item.created_at),
                    'active': item.active
                }
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            return e.to_response()
        
        except Exception as e:
            logger.error(f"Error al obtener item por ID: {str(e)}")
            return {
                'status': False,
                'message': f"Error al obtener item: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def get_item_by_name(self, name: str, exact_match: bool = True) -> Tuple[Dict, HTTPStatus]:
        """
        Obtiene item(s) por nombre.
        
        Args:
            name: Nombre del item
            exact_match: Si buscar coincidencia exacta o parcial
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            result = self._repository.find_by_name(name, exact_match)
            
            # Si es búsqueda parcial, puede retornar lista
            if not exact_match and isinstance(result, list):
                items_data = [
                    {
                        'id': item.id,
                        'name': item.name,
                        'pricing': item.pricing,
                        'uuid': item.uuid,
                        'created_at': str(item.created_at)
                    } for item in result
                ]
                
                return {
                    'status': True,
                    'message': f"Se encontraron {len(items_data)} items",
                    'data': items_data,
                    'total': len(items_data)
                }, HTTPStatus.OK
            
            # Búsqueda exacta retorna un solo item
            return {
                'status': True,
                'message': 'Item encontrado',
                'data': {
                    'id': result.id,
                    'name': result.name,
                    'pricing': result.pricing,
                    'uuid': result.uuid,
                    'created_at': str(result.created_at)
                }
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            return e.to_response()
        
        except Exception as e:
            logger.error(f"Error al buscar item por nombre: {str(e)}")
            return {
                'status': False,
                'message': f"Error al buscar item: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def get_all_items(self, args: Optional[Dict] = None) -> Tuple[Dict, HTTPStatus]:
        """
        Obtiene todos los items o uno específico según argumentos.
        
        Args:
            args: Argumentos de búsqueda (id, item_name)
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Si hay ID específico
            if args and args.get('id'):
                return self.get_item_by_id(args['id'])
            
            # Si hay nombre específico
            if args and args.get('item_name'):
                return self.get_item_by_name(args['item_name'], exact_match=False)
            
            # Obtener todos los items
            items = self._repository.find_all(active_only=True)
            
            items_data = [
                {
                    'id': item.id,
                    'name': item.name,
                    'pricing': item.pricing,
                    'uuid': item.uuid,
                    'created_at': str(item.created_at),
                    'active': item.active
                } for item in items
            ]
            
            return {
                'status': True,
                'message': 'Items obtenidos exitosamente',
                'data': items_data,
                'total': len(items_data)
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            return e.to_response()
        
        except Exception as e:
            logger.error(f"Error al obtener items: {str(e)}")
            return {
                'status': False,
                'message': f"Error al obtener items: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def delete_item(self, item_id: int) -> Tuple[Dict, HTTPStatus]:
        """
        Elimina un item (soft delete).
        
        Args:
            item_id: ID del item a eliminar
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Buscar item
            item = self._repository.find_by_id(item_id)
            
            # Eliminar (soft delete)
            self._repository.delete(item)
            self._repository.commit()
            
            logger.info(f"Item eliminado: {item.name} (ID: {item_id})")
            
            return {
                'status': True,
                'message': 'Item eliminado exitosamente',
                'data': {
                    'id': item_id,
                    'name': item.name
                }
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            self._repository.rollback()
            return e.to_response()
        
        except Exception as e:
            self._repository.rollback()
            logger.error(f"Error al eliminar item: {str(e)}")
            return {
                'status': False,
                'message': f"Error al eliminar item: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR