from typing import Dict, List, Tuple, Optional
from http import HTTPStatus
from app.utils import logger
from ..interfaces import (
    ItemRepositoryInterface,
    TierRepositoryInterface,
    PaymentRelationshipRepositoryInterface
)
from ..validators import PaymentValidator, DeleteValidator
from ..exceptions import (
    PaymentBaseException,
    EntityNotFoundException,
    RelationshipNotFoundException,
    ValidationException
)


class PaymentService:
    """
    Servicio de dominio para Payments.
    Cumple con SRP: Solo maneja lógica de negocio de Payments.
    Cumple con DIP: Depende de abstracciones (interfaces).
    Cumple con OCP: Extensible sin modificación.
    """
    
    def __init__(
        self,
        item_repository: ItemRepositoryInterface,
        tier_repository: TierRepositoryInterface,
        relationship_repository: PaymentRelationshipRepositoryInterface
    ):
        """
        Constructor con inyección de dependencias.
        
        Args:
            item_repository: Implementación de ItemRepositoryInterface
            tier_repository: Implementación de TierRepositoryInterface
            relationship_repository: Implementación de PaymentRelationshipRepositoryInterface
        """
        self._item_repo = item_repository
        self._tier_repo = tier_repository
        self._relationship_repo = relationship_repository
        self._validator = PaymentValidator
        self._delete_validator = DeleteValidator
    
    def create_payment(self, data: Dict) -> Tuple[Dict, HTTPStatus]:
        """
        Crea un nuevo payment con sus relaciones.
        
        Args:
            data: Datos del payment a crear
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Validar datos
            validated_data = self._validator.validate_payment_creation(data)
            
            # Obtener siguiente payment_id
            payment_id = self._relationship_repo.get_next_payment_id()
            payment_name = validated_data['payment_name']
            
            # Validar existencia de tiers e items
            tier_ids = set()
            item_ids = set()
            
            for rel in validated_data['relationships']:
                tier_ids.add(rel['tier_id'])
                for item in rel['items_per_tier']:
                    item_ids.add(item['item_id'])
            
            # Verificar que existen todos los tiers
            for tier_id in tier_ids:
                self._tier_repo.find_by_id(tier_id)  # Lanzará excepción si no existe
            
            # Verificar que existen todos los items
            for item_id in item_ids:
                self._item_repo.find_by_id(item_id)  # Lanzará excepción si no existe
            
            # Crear relaciones
            created_relations = []
            for rel in validated_data['relationships']:
                tier_id = rel['tier_id']
                
                for item in rel['items_per_tier']:
                    item_id = item['item_id']
                    
                    relation = self._relationship_repo.create_relationship(
                        payment_id=payment_id,
                        tier_id=tier_id,
                        item_id=item_id,
                        payment_name=payment_name
                    )
                    
                    created_relations.append({
                        'payment_id': payment_id,
                        'tier_id': tier_id,
                        'item_id': item_id
                    })
            
            # Commit de la transacción
            self._relationship_repo.commit()
            
            logger.info(f"Payment creado: ID {payment_id}, {len(created_relations)} relaciones")
            
            return {
                'status': True,
                'message': 'Payment creado exitosamente',
                'data': {
                    'payment_id': payment_id,
                    'payment_name': payment_name,
                    'relations_created': len(created_relations)
                }
            }, HTTPStatus.CREATED
            
        except EntityNotFoundException as e:
            self._relationship_repo.rollback()
            return e.to_response()
        
        except PaymentBaseException as e:
            self._relationship_repo.rollback()
            logger.error(f"Error de validación al crear payment: {e.message}")
            return e.to_response()
        
        except Exception as e:
            self._relationship_repo.rollback()
            logger.error(f"Error inesperado al crear payment: {str(e)}")
            return {
                'status': False,
                'message': f"Error al crear payment: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def update_payment(self, data: Dict) -> Tuple[Dict, HTTPStatus]:
        """
        Actualiza un payment existente.
        
        Args:
            data: Datos del payment a actualizar
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Validar datos
            validated_data = self._validator.validate_payment_update(data)
            payment_id = validated_data['id_payment']
            
            # Verificar que existe el payment
            existing_relations = self._relationship_repo.find_by_payment_id(payment_id)
            
            updates_made = []
            
            # Actualizar nombre si se proporciona
            if 'payment_name' in validated_data:
                self._relationship_repo.update_payment_name(
                    existing_relations,
                    validated_data['payment_name']
                )
                updates_made.append('payment_name')
            
            # Actualizar relaciones existentes
            if 'relationships' in validated_data:
                for rel_update in validated_data['relationships']:
                    # Actualizar tier si se proporciona nuevo
                    if 'new_tier_id' in rel_update:
                        # Verificar que existe el nuevo tier
                        self._tier_repo.find_by_id(rel_update['new_tier_id'])
                        
                        # Buscar relaciones a actualizar
                        relations = self._relationship_repo.find_by_payment_id(
                            payment_id,
                            tier_id=rel_update['tier_id']
                        )
                        
                        self._relationship_repo.update_tier_in_relationships(
                            relations,
                            rel_update['new_tier_id']
                        )
                        updates_made.append(f"tier_{rel_update['tier_id']}_to_{rel_update['new_tier_id']}")
                    
                    # Actualizar items si se proporcionan nuevos
                    for item_update in rel_update.get('items_per_tier', []):
                        if 'new_item_id' in item_update:
                            # Verificar que existe el nuevo item
                            self._item_repo.find_by_id(item_update['new_item_id'])
                            
                            # Buscar relaciones a actualizar
                            relations = self._relationship_repo.find_by_payment_id(
                                payment_id,
                                tier_id=rel_update['tier_id'],
                                item_id=item_update['item_id']
                            )
                            
                            self._relationship_repo.update_item_in_relationships(
                                relations,
                                item_update['new_item_id']
                            )
                            updates_made.append(f"item_{item_update['item_id']}_to_{item_update['new_item_id']}")
            
            # Agregar nuevas relaciones
            if 'new_relationships' in validated_data:
                payment_name = validated_data.get('payment_name')
                if not payment_name:
                    # Obtener nombre actual del payment
                    payment_name = existing_relations[0].payment_name
                
                for new_rel in validated_data['new_relationships']:
                    # Verificar existencia de tier e items
                    self._tier_repo.find_by_id(new_rel['tier_id'])
                    
                    for item in new_rel['items_per_tier']:
                        self._item_repo.find_by_id(item['item_id'])
                        
                        self._relationship_repo.create_relationship(
                            payment_id=payment_id,
                            tier_id=new_rel['tier_id'],
                            item_id=item['item_id'],
                            payment_name=payment_name
                        )
                        updates_made.append(f"new_relation_tier_{new_rel['tier_id']}_item_{item['item_id']}")
            
            # Commit de la transacción
            self._relationship_repo.commit()
            
            if not updates_made:
                return {
                    'status': True,
                    'message': 'No se realizaron cambios'
                }, HTTPStatus.OK
            
            logger.info(f"Payment {payment_id} actualizado: {len(updates_made)} cambios")
            
            return {
                'status': True,
                'message': 'Payment actualizado exitosamente',
                'data': {
                    'payment_id': payment_id,
                    'updates_made': len(updates_made),
                    'details': updates_made
                }
            }, HTTPStatus.OK
            
        except (EntityNotFoundException, RelationshipNotFoundException) as e:
            self._relationship_repo.rollback()
            return e.to_response()
        
        except PaymentBaseException as e:
            self._relationship_repo.rollback()
            logger.error(f"Error de validación al actualizar payment: {e.message}")
            return e.to_response()
        
        except Exception as e:
            self._relationship_repo.rollback()
            logger.error(f"Error inesperado al actualizar payment: {str(e)}")
            return {
                'status': False,
                'message': f"Error al actualizar payment: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def get_payments(self, args: Optional[Dict] = None) -> Tuple[Dict, HTTPStatus]:
        """
        Obtiene payments con estructura jerárquica.
        
        Args:
            args: Argumentos de búsqueda (payment_id, tier_id)
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Validar y obtener payment IDs
            if args and args.get('payment_id'):
                payment_ids = [args['payment_id']]
            else:
                payment_ids = self._relationship_repo.get_all_payment_ids()
            
            # Validar tier_id si se proporciona
            tier_id = None
            if args and args.get('tier_id'):
                tier_id = args['tier_id']
                if tier_id == 0:
                    tier_id = None
            
            # Construir estructura de datos
            payments_data = []
            
            for payment_id in payment_ids:
                try:
                    # Obtener relaciones del payment
                    relations = self._relationship_repo.find_by_payment_id(payment_id, tier_id)
                    
                    # Obtener nombre del payment
                    payment_name = relations[0].payment_name if relations else f"Payment {payment_id}"
                    
                    # Agrupar por tiers
                    tiers_dict = {}
                    for rel in relations:
                        if rel.tier_id not in tiers_dict:
                            # Obtener datos del tier
                            tier = self._tier_repo.find_by_id(rel.tier_id)
                            tiers_dict[rel.tier_id] = {
                                'tier_id': rel.tier_id,
                                'tier_name': tier.name,
                                'items': []
                            }
                        
                        # Obtener datos del item
                        item = self._item_repo.find_by_id(rel.item_id)
                        item_data = {
                            'item_id': rel.item_id,
                            'item_name': item.name,
                            'pricing': item.pricing
                        }
                        
                        # Evitar duplicados
                        if item_data not in tiers_dict[rel.tier_id]['items']:
                            tiers_dict[rel.tier_id]['items'].append(item_data)
                    
                    payment_structure = {
                        'payment_id': payment_id,
                        'payment_name': payment_name,
                        'tiers': list(tiers_dict.values())
                    }
                    
                    payments_data.append(payment_structure)
                    
                except (EntityNotFoundException, RelationshipNotFoundException):
                    # Si no se encuentra un payment específico, continuar con otros
                    continue
            
            if not payments_data:
                return {
                    'status': False,
                    'message': 'No se encontraron payments',
                    'data': []
                }, HTTPStatus.NOT_FOUND
            
            return {
                'status': True,
                'message': 'Payments obtenidos exitosamente',
                'data': payments_data,
                'total': len(payments_data)
            }, HTTPStatus.OK
            
        except Exception as e:
            logger.error(f"Error al obtener payments: {str(e)}")
            return {
                'status': False,
                'message': f"Error al obtener payments: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def delete_payment_objects(self, data: Dict) -> Tuple[Dict, HTTPStatus]:
        """
        Elimina items, tiers o payments completos.
        
        Args:
            data: Datos con id_item, id_tiers o payment
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Validar datos
            validated_data = self._delete_validator.validate_delete_operation(data)
            
            deleted_info = {
                'items': [],
                'tiers': [],
                'relations': []
            }
            
            # Eliminar item y sus relaciones
            if 'id_item' in validated_data:
                item_id = validated_data['id_item']
                item = self._item_repo.find_by_id(item_id)
                
                # Buscar y eliminar relaciones
                try:
                    relations = self._relationship_repo.find_by_item_id(item_id)
                    for rel in relations:
                        self._relationship_repo.delete(rel)
                        deleted_info['relations'].append(f"Relation ID: {rel.id}")
                except RelationshipNotFoundException:
                    pass  # No hay relaciones, continuar
                
                # Eliminar item
                self._item_repo.delete(item)
                deleted_info['items'].append(f"Item: {item.name} (ID: {item_id})")
            
            # Eliminar tier y sus relaciones
            elif 'id_tiers' in validated_data:
                tier_id = validated_data['id_tiers']
                tier = self._tier_repo.find_by_id(tier_id)
                
                # Buscar y eliminar relaciones
                try:
                    relations = self._relationship_repo.find_by_tier_id(tier_id)
                    for rel in relations:
                        self._relationship_repo.delete(rel)
                        deleted_info['relations'].append(f"Relation ID: {rel.id}")
                except RelationshipNotFoundException:
                    pass  # No hay relaciones, continuar
                
                # Eliminar tier
                self._tier_repo.delete(tier)
                deleted_info['tiers'].append(f"Tier: {tier.name} (ID: {tier_id})")
            
            # Eliminar payment (solo relaciones)
            elif 'payment' in validated_data:
                payment_id = validated_data['payment']
                
                # Buscar y eliminar relaciones
                relations = self._relationship_repo.find_by_payment_id(payment_id)
                for rel in relations:
                    self._relationship_repo.delete(rel)
                    deleted_info['relations'].append(
                        f"Payment {rel.payment_id} -> Tier {rel.tier_id} -> Item {rel.item_id}"
                    )
            
            # Commit de la transacción
            self._relationship_repo.commit()
            
            total_deleted = (
                len(deleted_info['items']) +
                len(deleted_info['tiers']) +
                len(deleted_info['relations'])
            )
            
            logger.info(f"Eliminación completada: {total_deleted} elementos")
            
            return {
                'status': True,
                'message': 'Elementos eliminados exitosamente',
                'data': deleted_info,
                'total_deleted': total_deleted
            }, HTTPStatus.OK
            
        except (EntityNotFoundException, RelationshipNotFoundException) as e:
            self._relationship_repo.rollback()
            return e.to_response()
        
        except PaymentBaseException as e:
            self._relationship_repo.rollback()
            logger.error(f"Error de validación al eliminar: {e.message}")
            return e.to_response()
        
        except Exception as e:
            self._relationship_repo.rollback()
            logger.error(f"Error inesperado al eliminar: {str(e)}")
            return {
                'status': False,
                'message': f"Error al eliminar: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR
    
    def delete_payment_relations(self, data: Dict) -> Tuple[Dict, HTTPStatus]:
        """
        Elimina relaciones específicas de payment.
        
        Args:
            data: Datos con payment, id_tiers y/o id_item
            
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Validar datos
            validated_data = self._delete_validator.validate_delete_relations(data)
            
            if not validated_data:
                return {
                    'status': False,
                    'message': 'Debe proporcionar al menos un parámetro'
                }, HTTPStatus.BAD_REQUEST
            
            payment_id = validated_data.get('payment')
            tier_id = validated_data.get('id_tiers')
            item_id = validated_data.get('id_item')
            
            # Buscar relaciones
            relations = self._relationship_repo.find_by_payment_id(
                payment_id,
                tier_id=tier_id,
                item_id=item_id
            )
            
            # Eliminar relaciones
            deleted_relations = []
            for rel in relations:
                self._relationship_repo.delete(rel)
                deleted_relations.append({
                    'payment_id': rel.payment_id,
                    'tier_id': rel.tier_id,
                    'item_id': rel.item_id
                })
            
            # Commit de la transacción
            self._relationship_repo.commit()
            
            logger.info(f"Eliminadas {len(deleted_relations)} relaciones")
            
            return {
                'status': True,
                'message': 'Relaciones eliminadas exitosamente',
                'data': {
                    'deleted_relations': deleted_relations,
                    'total': len(deleted_relations)
                }
            }, HTTPStatus.OK
            
        except RelationshipNotFoundException as e:
            self._relationship_repo.rollback()
            return e.to_response()
        
        except PaymentBaseException as e:
            self._relationship_repo.rollback()
            logger.error(f"Error de validación al eliminar relaciones: {e.message}")
            return e.to_response()
        
        except Exception as e:
            self._relationship_repo.rollback()
            logger.error(f"Error inesperado al eliminar relaciones: {str(e)}")
            return {
                'status': False,
                'message': f"Error al eliminar relaciones: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR