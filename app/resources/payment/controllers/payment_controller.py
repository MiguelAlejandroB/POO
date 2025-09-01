from flask_restx import Resource, Namespace, fields, reqparse
from http import HTTPStatus
from app.auth.decorators import token_required
from ..dependencies import get_dependencies


# Namespace
ns_payment = Namespace("payment", description="Operaciones CRUD para el sistema de pagos")

# =====================================================================
# MODELOS API - Separados de la lógica (SRP)
# =====================================================================

item_model = ns_payment.model('ItemModel', {
    'name': fields.String(required=True, description='Nombre del item'),
    'pricing': fields.Raw(required=True, description='Pricing del item')
})

tier_model = ns_payment.model('TierModel', {
    'name': fields.String(required=True, description='Nombre del tier'),
})

item_update_model = ns_payment.model('ItemUpdateModel', {
    'id': fields.Integer(required=True, description='ID del item'),
    'name': fields.String(required=False, description='Nuevo nombre del item'),
    'pricing': fields.Raw(required=False, description='Nuevo pricing del item')
})

tier_update_model = ns_payment.model('TierUpdateModel', {
    'id': fields.Integer(required=True, description='ID del tier'),
    'name': fields.String(required=False, description='Nuevo nombre del tier')
})

payment_create_model = ns_payment.model('PaymentCreateModel', {
    'payment_name': fields.String(required=True, description='Nombre del payment'),
    'relationships': fields.List(fields.Nested(ns_payment.model('RelationshipCreate', {
        'tier_id': fields.Integer(required=True, description='ID del tier'),
        'items_per_tier': fields.List(fields.Nested(ns_payment.model('ItemsPerTierCreate', {
            'item_id': fields.Integer(required=True, description='ID del item'),
        })))
    })))
})

payment_update_model = ns_payment.model('PaymentUpdateModel', {
    'id_payment': fields.Integer(required=True, description='ID del payment'),
    'payment_name': fields.String(required=False, description='Nuevo nombre del payment'),
    'relationships': fields.List(fields.Nested(ns_payment.model('RelationshipUpdate', {
        'tier_id': fields.Integer(required=True, description='ID del tier'),
        'new_tier_id': fields.Integer(required=False, description='Nuevo ID del tier'),
        'items_per_tier': fields.List(fields.Nested(ns_payment.model('ItemsPerTierUpdate', {
            'item_id': fields.Integer(required=True, description='ID del item'),
            'new_item_id': fields.Integer(required=False, description='Nuevo ID del item'),
        })))
    }))),
    'new_relationships': fields.List(fields.Nested(ns_payment.model('NewRelationship', {
        'tier_id': fields.Integer(required=True, description='ID del tier'),
        'items_per_tier': fields.List(fields.Nested(ns_payment.model('NewItemsPerTier', {
            'item_id': fields.Integer(required=True, description='ID del item'),
        })))
    })))
})

# =====================================================================
# PARSERS - Separados de la lógica (SRP)
# =====================================================================

payment_delete_parser = reqparse.RequestParser()
payment_delete_parser.add_argument("payment", required=False, type=int, location="args", 
                                  help="ID del payment")
payment_delete_parser.add_argument("id_tiers", required=False, type=int, location="args", 
                                  help="ID del tier")
payment_delete_parser.add_argument("id_item", required=False, type=int, location="args", 
                                  help="ID del item")

tier_get_parser = reqparse.RequestParser()
tier_get_parser.add_argument("id", required=False, type=int, location="args", 
                            help="ID específico del tier")
tier_get_parser.add_argument("tier_name", required=False, type=str, location="args", 
                            help="Nombre del tier")

item_get_parser = reqparse.RequestParser()
item_get_parser.add_argument("id", required=False, type=int, location="args", 
                            help="ID específico del item")
item_get_parser.add_argument("item_name", required=False, type=str, location="args", 
                            help="Nombre del item")

payment_get_parser = reqparse.RequestParser()
payment_get_parser.add_argument("payment_id", required=False, type=int, default=0, 
                               location="args", help="ID del payment")
payment_get_parser.add_argument("tier_id", required=False, type=int, default=0, 
                               location="args", help="ID del tier para filtrar")

# =====================================================================
# DOCUMENTACIÓN - Centralizada y reutilizable (DRY)
# =====================================================================

STANDARD_RESPONSES = {
    int(HTTPStatus.UNAUTHORIZED): 'No autorizado',
    int(HTTPStatus.FORBIDDEN): 'Prohibido',
    int(HTTPStatus.INTERNAL_SERVER_ERROR): 'Error interno del servidor'
}

CREATE_RESPONSES = {
    **STANDARD_RESPONSES,
    int(HTTPStatus.CREATED): 'Creado exitosamente',
    int(HTTPStatus.BAD_REQUEST): 'Error de validación',
    int(HTTPStatus.NOT_FOUND): 'No encontrado'
}

UPDATE_RESPONSES = {
    **STANDARD_RESPONSES,
    int(HTTPStatus.OK): 'Actualizado exitosamente',
    int(HTTPStatus.BAD_REQUEST): 'Error de validación',
    int(HTTPStatus.NOT_FOUND): 'No encontrado'
}

GET_RESPONSES = {
    **STANDARD_RESPONSES,
    int(HTTPStatus.OK): 'Obtenido exitosamente',
    int(HTTPStatus.NOT_FOUND): 'No encontrado'
}

DELETE_RESPONSES = {
    **STANDARD_RESPONSES,
    int(HTTPStatus.OK): 'Eliminado exitosamente',
    int(HTTPStatus.BAD_REQUEST): 'Error de validación',
    int(HTTPStatus.NOT_FOUND): 'No encontrado'
}

# =====================================================================
# CONTROLADORES - Solo manejo HTTP (SRP)
# =====================================================================

@ns_payment.route('/items')
class ItemsResource(Resource):
    """Controlador para operaciones CRUD de Items"""
    
    @ns_payment.doc('create_item', responses=CREATE_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(item_model)
    @token_required
    def post(current_user, self):
        """Crea un nuevo item"""
        deps = get_dependencies()
        return deps['item_service'].create_item(ns_payment.payload)
    
    @ns_payment.doc('get_items', responses=GET_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(item_get_parser)
    @token_required
    def get(current_user, self):
        """Obtiene items"""
        deps = get_dependencies()
        args = item_get_parser.parse_args()
        return deps['item_service'].get_all_items(args)
    
    @ns_payment.doc('update_item', responses=UPDATE_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(item_update_model)
    @token_required
    def put(current_user, self):
        """Actualiza un item"""
        deps = get_dependencies()
        return deps['item_service'].update_item(ns_payment.payload)


@ns_payment.route('/tiers')
class TiersResource(Resource):
    """Controlador para operaciones CRUD de Tiers"""
    
    @ns_payment.doc('create_tier', responses=CREATE_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(tier_model)
    @token_required
    def post(current_user, self):
        """Crea un nuevo tier"""
        deps = get_dependencies()
        return deps['tier_service'].create_tier(ns_payment.payload)
    
    @ns_payment.doc('get_tiers', responses=GET_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(tier_get_parser)
    @token_required
    def get(current_user, self):
        """Obtiene tiers"""
        deps = get_dependencies()
        args = tier_get_parser.parse_args()
        return deps['tier_service'].get_all_tiers(args)
    
    @ns_payment.doc('update_tier', responses=UPDATE_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(tier_update_model)
    @token_required
    def put(current_user, self):
        """Actualiza un tier"""
        deps = get_dependencies()
        return deps['tier_service'].update_tier(ns_payment.payload)


@ns_payment.route('/payments')
class PaymentsResource(Resource):
    """Controlador para operaciones CRUD de Payments"""
    
    @ns_payment.doc('create_payment', responses=CREATE_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(payment_create_model)
    @token_required
    def post(current_user, self):
        """Crea un nuevo payment con relaciones"""
        deps = get_dependencies()
        return deps['payment_service'].create_payment(ns_payment.payload)
    
    @ns_payment.doc('get_payments', responses=GET_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(payment_get_parser)
    @token_required
    def get(current_user, self):
        """Obtiene payments con estructura jerárquica"""
        deps = get_dependencies()
        args = payment_get_parser.parse_args()
        return deps['payment_service'].get_payments(args)
    
    @ns_payment.doc('update_payment', responses=UPDATE_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(payment_update_model)
    @token_required
    def put(current_user, self):
        """Actualiza un payment existente"""
        deps = get_dependencies()
        return deps['payment_service'].update_payment(ns_payment.payload)
    
    @ns_payment.doc('delete_payment', responses=DELETE_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(payment_delete_parser)
    @token_required
    def delete(current_user, self):
        """Elimina objetos del payment (items, tiers o relaciones)"""
        deps = get_dependencies()
        data = payment_delete_parser.parse_args()
        return deps['payment_service'].delete_payment_objects(data)


@ns_payment.route('/payments/relations')
class PaymentRelationsResource(Resource):
    """Controlador para operaciones de relaciones de Payment"""
    
    @ns_payment.doc('delete_payment_relations', responses=DELETE_RESPONSES, security='Bearer Auth')
    @ns_payment.expect(payment_delete_parser)
    @token_required
    def delete(current_user, self):
        """Elimina relaciones específicas del payment"""
        deps = get_dependencies()
        data = payment_delete_parser.parse_args()
        return deps['payment_service'].delete_payment_relations(data)


@ns_payment.route('/payments/default')
class DefaultPaymentResource(Resource):
    """Controlador para crear configuración por defecto"""
    
    @ns_payment.doc('create_default_payment', responses=CREATE_RESPONSES, security='Bearer Auth')
    @token_required
    def post(current_user, self):
        """Crea la configuración por defecto de tiers, items y relaciones"""
        deps = get_dependencies()
        return deps['default_service'].create_default_payment()


# Exportar el namespace para registrarlo en la aplicación
__all__ = ['ns_payment']