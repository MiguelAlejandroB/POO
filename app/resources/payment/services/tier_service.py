from typing import Dict, List, Tuple, Optional
from http import HTTPStatus
from app.utils import logger
from ..interfaces import TierRepositoryInterface
from ..validators import TierValidator
from ..exceptions import (
    PaymentBaseException,
    EntityNotFoundException,
    EntityAlreadyExistsException
)


class TierService:
    """
    Servicio de dominio para Tiers.
    Cumple con SRP: Solo maneja lógica de negocio de Tiers.
    Cumple con DIP: Depende de abstracciones (interfaces).
    Cumple con OCP: Extensible sin modificación.
    """
    
    def __init__(self, repository: TierRepositoryInterface):
        """
        Constructor con inyección de dependencias.
        
        Args:
            repository: Implementación de TierRepositoryInterface
        """
        self._repository = repository
        self._validator = TierValidator
    
    def create_tier(self, data: Dict) -> Tuple[Dict, HTTPStatus]:
        """
        Crea un nuevo tier.
        
        Args:
            data: Datos del tier a crear
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Validar datos
            validated_data = self._validator.validate_tier_creation(data)
            
            # Crear tier
            tier = self._repository.create(name=validated_data['name'])
            
            # Commit de la transacción
            self._repository.commit()
            
            logger.info(f"Tier creado exitosamente: {tier.name}")
            
            return {
                'status': True,
                'message': 'Tier creado exitosamente',
                'data': {
                    'id': tier.id,
                    'name': tier.name
                }
            }, HTTPStatus.CREATED
            
        except (EntityAlreadyExistsException, EntityNotFoundException) as e:
            self._repository.rollback()
            return e.to_response()
        
        except PaymentBaseException as e:
            self._repository.rollback()
            logger.error(f"Error de validación al crear tier: {e.message}")
            return e.to_response()
        
        except Exception as e:
            self._repository.rollback()
            logger.error(f"Error inesperado al crear tier: {str(e)}")
            return {
                'status': False,
                'message': f"Error al crear tier: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def update_tier(self, data: Dict) -> Tuple[Dict, HTTPStatus]:
        """
        Actualiza un tier existente.
        
        Args:
            data: Datos del tier a actualizar
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Validar datos
            validated_data = self._validator.validate_tier_update(data)
            
            # Buscar tier
            tier = self._repository.find_by_id(validated_data['id'])
            
            # Actualizar nombre si está presente
            if 'name' in validated_data:
                self._repository.update_name(tier, validated_data['name'])
                
                # Commit de la transacción
                self._repository.commit()
                
                logger.info(f"Tier {tier.id} actualizado: name -> {validated_data['name']}")
                
                return {
                    'status': True,
                    'message': 'Tier actualizado exitosamente',
                    'data': {
                        'id': tier.id,
                        'updated_fields': ['name']
                    }
                }, HTTPStatus.OK
            
            return {
                'status': True,
                'message': 'No se proporcionaron campos para actualizar'
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            self._repository.rollback()
            return e.to_response()
        
        except PaymentBaseException as e:
            self._repository.rollback()
            logger.error(f"Error de validación al actualizar tier: {e.message}")
            return e.to_response()
        
        except Exception as e:
            self._repository.rollback()
            logger.error(f"Error inesperado al actualizar tier: {str(e)}")
            return {
                'status': False,
                'message': f"Error al actualizar tier: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def get_tier_by_id(self, tier_id: int) -> Tuple[Dict, HTTPStatus]:
        """
        Obtiene un tier por ID.
        
        Args:
            tier_id: ID del tier
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            tier = self._repository.find_by_id(tier_id)
            
            return {
                'status': True,
                'message': 'Tier encontrado',
                'data': {
                    'id': tier.id,
                    'name': tier.name,
                    'uuid': tier.uuid,
                    'created_at': str(tier.created_at),
                    'active': tier.active
                }
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            return e.to_response()
        
        except Exception as e:
            logger.error(f"Error al obtener tier por ID: {str(e)}")
            return {
                'status': False,
                'message': f"Error al obtener tier: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def get_tier_by_name(self, name: str, exact_match: bool = True) -> Tuple[Dict, HTTPStatus]:
        """
        Obtiene tier(s) por nombre.
        
        Args:
            name: Nombre del tier
            exact_match: Si buscar coincidencia exacta o parcial
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            result = self._repository.find_by_name(name, exact_match)
            
            # Si es búsqueda parcial, puede retornar lista
            if not exact_match and isinstance(result, list):
                tiers_data = [
                    {
                        'id': tier.id,
                        'name': tier.name,
                        'uuid': tier.uuid,
                        'created_at': str(tier.created_at)
                    } for tier in result
                ]
                
                return {
                    'status': True,
                    'message': f"Se encontraron {len(tiers_data)} tiers",
                    'data': tiers_data,
                    'total': len(tiers_data)
                }, HTTPStatus.OK
            
            # Búsqueda exacta retorna un solo tier
            return {
                'status': True,
                'message': 'Tier encontrado',
                'data': {
                    'id': result.id,
                    'name': result.name,
                    'uuid': result.uuid,
                    'created_at': str(result.created_at)
                }
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            return e.to_response()
        
        except Exception as e:
            logger.error(f"Error al buscar tier por nombre: {str(e)}")
            return {
                'status': False,
                'message': f"Error al buscar tier: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def get_all_tiers(self, args: Optional[Dict] = None) -> Tuple[Dict, HTTPStatus]:
        """
        Obtiene todos los tiers o uno específico según argumentos.
        
        Args:
            args: Argumentos de búsqueda (id, tier_name)
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Si hay ID específico
            if args and args.get('id'):
                return self.get_tier_by_id(args['id'])
            
            # Si hay nombre específico
            if args and args.get('tier_name'):
                return self.get_tier_by_name(args['tier_name'], exact_match=False)
            
            # Obtener todos los tiers
            tiers = self._repository.find_all(active_only=True)
            
            tiers_data = [
                {
                    'id': tier.id,
                    'name': tier.name,
                    'uuid': tier.uuid,
                    'created_at': str(tier.created_at),
                    'active': tier.active
                } for tier in tiers
            ]
            
            return {
                'status': True,
                'message': 'Tiers obtenidos exitosamente',
                'data': tiers_data,
                'total': len(tiers_data)
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            return e.to_response()
        
        except Exception as e:
            logger.error(f"Error al obtener tiers: {str(e)}")
            return {
                'status': False,
                'message': f"Error al obtener tiers: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def delete_tier(self, tier_id: int) -> Tuple[Dict, HTTPStatus]:
        """
        Elimina un tier (soft delete).
        
        Args:
            tier_id: ID del tier a eliminar
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Buscar tier
            tier = self._repository.find_by_id(tier_id)
            
            # Eliminar (soft delete)
            self._repository.delete(tier)
            self._repository.commit()
            
            logger.info(f"Tier eliminado: {tier.name} (ID: {tier_id})")
            
            return {
                'status': True,
                'message': 'Tier eliminado exitosamente',
                'data': {
                    'id': tier_id,
                    'name': tier.name
                }
            }, HTTPStatus.OK
            
        except EntityNotFoundException as e:
            self._repository.rollback()
            return e.to_response()
        
        except Exception as e:
            self._repository.rollback()
            logger.error(f"Error al eliminar tier: {str(e)}")
            return {
                'status': False,
                'message': f"Error al eliminar tier: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def create_default_tiers(self, default_names: List[str]) -> Tuple[Dict, HTTPStatus]:
        """
        Crea tiers por defecto si no existen.
        
        Args:
            default_names: Lista de nombres de tiers por defecto
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Verificar si ya existen
            existing = self._repository.find_by_names_list(default_names)
            
            if existing:
                existing_names = [tier.name for tier in existing]
                return {
                    'status': False,
                    'message': f"Ya existen los siguientes Tiers: {', '.join(existing_names)}"
                }, HTTPStatus.BAD_REQUEST
            
            # Crear tiers por defecto
            created_tiers = []
            for name in default_names:
                tier = self._repository.create(name=name)
                created_tiers.append({
                    'id': tier.id,
                    'name': tier.name
                })
            
            # Commit de la transacción
            self._repository.commit()
            
            logger.info(f"Tiers por defecto creados: {', '.join(default_names)}")
            
            return {
                'status': True,
                'message': 'Tiers por defecto creados exitosamente',
                'data': created_tiers
            }, HTTPStatus.CREATED
            
        except Exception as e:
            self._repository.rollback()
            logger.error(f"Error al crear tiers por defecto: {str(e)}")
            return {
                'status': False,
                'message': f"Error al crear tiers por defecto: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR