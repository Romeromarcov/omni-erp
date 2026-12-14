from rest_framework import permissions

# Mapeo completo app_label -> módulo RBAC (PoliticaAccesoRol.MODULO_CHOICES)
APP_LABEL_TO_RBAC_MODULO: dict[str, str] = {
    "core": "core",
    "localizacion": "core",
    "localizacion_ve": "fiscal",
    "finanzas": "finanzas",
    "fiscal": "fiscal",
    "contabilidad": "contabilidad",
    "gastos": "finanzas",
    "nomina": "nomina",
    "control_asistencia": "nomina",
    "servicio_cliente": "crm",
    "inventario": "inventario",
    "almacenes": "inventario",
    "proveedores": "compras",
    "compras": "compras",
    "cuentas_por_pagar": "compras",
    "crm": "crm",
    "connect": "crm",
    "ventas": "ventas",
    "cuentas_por_cobrar": "ventas",
    "cxc": "ventas",
    "cxc_lubrikca": "ventas",
    "bots_ingest": "core",
    "activaciones": "crm",
    "tareas": "core",
    "manufactura": "inventario",
    "rrhh": "nomina",
    "tesoreria": "tesoreria",
    "banca_electronica": "tesoreria",
    "configuracion_motor": "core",
    "auditoria": "core",
    "gestion_documental": "core",
    "gestion_aprobaciones": "core",
    "integration_hub": "core",
    "migracion_datos": "core",
    "despacho": "despacho",
    "flota": "despacho",
    "costos": "inventario",
    "agentes": "core",
    "personalizacion": "core",
    "academia": "core",
    "notificaciones": "core",
    "saas": "core",
    "eventos": "core",
    "sync": "ventas",
}

APP_LABEL_TO_MICRO_APP: dict[str, str] = {
    "core": "core",
    "configuracion_motor": "core",
    "localizacion": "core",
    "auditoria": "core",
    "notificaciones": "core",
    "saas": "core",
    "integration_hub": "core",
    "eventos": "core",
    "ventas": "ventas",
    "sync": "ventas",
    "crm": "crm",
    "connect": "connect",
    "cuentas_por_cobrar": "cobranza",
    "cxc": "cobranza",
    "cxc_lubrikca": "cxc-lubrikca",
    "compras": "compras",
    "cuentas_por_pagar": "compras",
    "proveedores": "proveedores",
    "inventario": "inventario",
    "almacenes": "inventario",
    "gastos": "gastos",
    "finanzas": "finanzas",
    "tesoreria": "tesoreria",
    "banca_electronica": "banca-electronica",
    "contabilidad": "contabilidad",
    "fiscal": "fiscal",
    "localizacion_ve": "fiscal",
    "rrhh": "rrhh",
    "nomina": "rrhh",
    "control_asistencia": "control-asistencia",
    "despacho": "despacho",
    "flota": "flota",
    "manufactura": "manufactura",
    "costos": "costos",
    "servicio_cliente": "servicio-cliente",
    "gestion_documental": "gestion-documental",
    "gestion_aprobaciones": "gestion-aprobaciones",
    "migracion_datos": "migracion-datos",
    "agentes": "agentes",
    "activaciones": "activaciones",
    "bots_ingest": "activaciones",
    "tareas": "tareas",
    "personalizacion": "personalizacion",
    "academia": "academia",
}

_CORE_MICRO_APPS = frozenset({"", "core", "onboarding", "integraciones", "configuracion"})


def empresa_tiene_modulo_activo(empresa, modulo: str) -> bool:
    """True si la empresa tiene habilitado el módulo (vacío = estándar activos; opt-in requiere mención explícita)."""
    from apps.core.services_onboarding import OPT_IN_MICRO_APPS, normalizar_slug_modulo

    mod = normalizar_slug_modulo(modulo)
    if mod in _CORE_MICRO_APPS:
        return True
    if empresa is None:
        return False
    activos = {normalizar_slug_modulo(m) for m in (getattr(empresa, "modulos_activos", None) or []) if str(m).strip()}
    if mod in OPT_IN_MICRO_APPS:
        return mod in activos
    if not activos:
        return True
    return mod in activos


_ADMIN_ROLE_NAMES = ("admin", "administrador", "administrador general", "gerente general")


def tiene_permiso_admin_empresa(user, empresa=None) -> bool:
    """True si ``user`` es superusuario Omni, staff o posee rol Administrador en ``empresa``."""
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "capability_token", None) is not None:
        return False
    if getattr(user, "es_superusuario_omni", False) or getattr(user, "is_superuser", False):
        return True

    from django.db.models import Q

    from apps.core.models import UsuarioRoles
    from apps.core.viewsets import get_empresas_visible

    empresas_visibles = get_empresas_visible(user)
    empresa_id = (
        getattr(empresa, "id_empresa", None) or getattr(empresa, "pk", empresa) if empresa is not None else None
    )

    if empresa_id is not None:
        if not empresas_visibles.filter(pk=empresa_id).exists():
            return False
        if getattr(user, "is_staff", False):
            return True
    else:
        if getattr(user, "is_staff", False):
            return True
        if not empresas_visibles.exists():
            return False

    nombre_q = Q()
    for nombre in _ADMIN_ROLE_NAMES:
        nombre_q |= Q(id_rol__nombre_rol__iexact=nombre)

    qs = UsuarioRoles.objects.filter(
        nombre_q,
        id_usuario=user,
        id_rol__activo=True,
    )
    if empresa_id is not None:
        visible_ids = set(empresas_visibles.values_list("id_empresa", flat=True))
        admin_scope_ids = {empresa_id}
        matriz_id = getattr(empresa, "empresa_matriz_id", None)
        if matriz_id is None:
            matriz_id = empresas_visibles.filter(pk=empresa_id).values_list("empresa_matriz_id", flat=True).first()
        if matriz_id is not None and matriz_id in visible_ids:
            admin_scope_ids.add(matriz_id)
        qs = qs.filter(Q(id_rol__id_empresa_id__in=admin_scope_ids) | Q(id_rol__id_empresa__isnull=True))
    else:
        qs = qs.filter(Q(id_rol__id_empresa__in=empresas_visibles) | Q(id_rol__id_empresa__isnull=True))
    return qs.exists()


def _resolver_empresa_objeto(obj):
    if obj is None:
        return None
    from apps.core.models import Empresa

    if isinstance(obj, Empresa):
        return obj
    if hasattr(obj, "id_empresa"):
        return obj.id_empresa
    if hasattr(obj, "empresa"):
        return obj.empresa
    return None


def _exigir_mfa_enrolado_si_aplica(request) -> None:
    """Lanza PermissionDenied (403 MFA_ENROLLMENT_REQUIRED) si el admin aún no confirmó TOTP."""
    from rest_framework.exceptions import PermissionDenied

    from apps.core.mfa import ruta_exenta_enrolamiento_mfa, usuario_pendiente_enrolar_mfa

    user = getattr(request, "user", None)
    if user is None or not getattr(user, "is_authenticated", False):
        return
    if getattr(user, "capability_token", None) is not None:
        return
    path = getattr(request, "path", "") or getattr(getattr(request, "_request", None), "path", "")
    if ruta_exenta_enrolamiento_mfa(path):
        return
    if usuario_pendiente_enrolar_mfa(user):
        raise PermissionDenied(
            detail={
                "detail": "La política de seguridad de la empresa exige enrolar 2FA/TOTP antes de operar.",
                "codigo": "MFA_ENROLLMENT_REQUIRED",
                "code": "MFA_ENROLLMENT_REQUIRED",
            },
            code="MFA_ENROLLMENT_REQUIRED",
        )


class IsMfaEnrolledIfRequired(permissions.BasePermission):
    """Bloquea endpoints de negocio con 403 MFA_ENROLLMENT_REQUIRED cuando requerir_mfa_admins aplica."""

    code = "MFA_ENROLLMENT_REQUIRED"
    message = "Debe configurar 2FA/TOTP antes de acceder a los endpoints operativos."

    def has_permission(self, request, view):
        _exigir_mfa_enrolado_si_aplica(request)
        return True


class IsEmpresaAdmin(permissions.BasePermission):
    """Permite acceso solo a superusuarios Omni o administradores de la empresa."""

    message = "Solo administradores de la empresa pueden realizar esta operación."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False
        return tiene_permiso_admin_empresa(user)

    def has_object_permission(self, request, view, obj):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False
        empresa = _resolver_empresa_objeto(obj)
        return tiene_permiso_admin_empresa(user, empresa)


class IsAdminOrReadOnly(permissions.BasePermission):
    """Allow authenticated users to read; restrict writes to staff only."""

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_staff


class IsOwnerOrAdmin(permissions.BasePermission):
    """Allow object access to its owner or staff users."""

    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True
        owner_field = getattr(view, "owner_field", "id_usuario")
        owner = getattr(obj, owner_field, None)
        if owner is None:
            return False
        owner_id = getattr(owner, "pk", owner)
        return owner_id == request.user.pk


class HasGranularAccess(permissions.BasePermission):
    """
    Evalúa acceso granular RBAC/ABAC (Módulo × Acción × Ámbito × Alcance).

    Las vistas pueden declarar ``rbac_modulo = "<modulo>"`` (y opcionalmente
    ``rbac_accion`` o ``rbac_alcance_requerido``) o ``rbac_exempt = True``.
    Si la vista no declara ``rbac_modulo``, se infiere automáticamente desde
    ``APP_LABEL_TO_RBAC_MODULO`` usando el ``app_label`` del modelo del ViewSet.
    """

    _METHOD_ACTION_MAP = {
        "GET": "VER",
        "HEAD": "VER",
        "OPTIONS": "VER",
        "POST": "CREAR",
        "PUT": "EDITAR",
        "PATCH": "EDITAR",
        "DELETE": "ELIMINAR",
    }
    _VIEW_ACTION_MAP = {
        "list": "VER",
        "retrieve": "VER",
        "create": "CREAR",
        "update": "EDITAR",
        "partial_update": "EDITAR",
        "destroy": "ELIMINAR",
        "aprobar": "APROBAR",
        "aplicar": "APROBAR",
        "revertir": "APROBAR",
        "rechazar": "APROBAR",
        "anular": "ANULAR",
        "exportar": "EXPORTAR",
    }

    @staticmethod
    def _resolver_modulo(view) -> str | None:
        if getattr(view, "rbac_exempt", False):
            return None
        explicit = getattr(view, "rbac_modulo", None)
        if explicit:
            return str(explicit).strip().lower()
        qs = getattr(view, "queryset", None)
        model = qs.model if qs is not None else None
        if model is None:
            ser = getattr(view, "serializer_class", None)
            model = getattr(getattr(ser, "Meta", None), "model", None)
        if model is None:
            return None
        return APP_LABEL_TO_RBAC_MODULO.get(model._meta.app_label, "core")

    @staticmethod
    def _resolver_contexto_rbac(request, view) -> tuple[str, str, str | None]:
        query_params = getattr(request, "query_params", getattr(request, "GET", {}))
        req_data = getattr(request, "data", None)
        view_action = getattr(view, "action", None)
        accion = (
            getattr(view, "rbac_accion", None)
            or (HasGranularAccess._VIEW_ACTION_MAP.get(str(view_action)) if view_action else None)
            or HasGranularAccess._METHOD_ACTION_MAP.get(request.method, "VER")
        )
        raw_ambito = (
            query_params.get("ambito") or (req_data.get("ambito") if isinstance(req_data, dict) else None) or "AMBOS"
        )
        ambito = str(raw_ambito).strip().upper()
        alcance_requerido = getattr(view, "rbac_alcance_requerido", None)
        return accion, ambito, alcance_requerido

    @staticmethod
    def _resolver_empresa_objeto(obj, *, _depth: int = 0):
        if obj is None or _depth > 3:
            return None
        for attr in ("id_empresa", "empresa"):
            emp = getattr(obj, attr, None)
            if emp is not None and hasattr(emp, "pk") and hasattr(emp, "nombre_legal"):
                return emp
        for parent_attr in (
            "id_pedido",
            "id_nota_venta",
            "id_factura",
            "id_nota_credito",
            "id_nota_credito_fiscal",
            "id_nota_debito_fiscal",
            "id_devolucion",
            "id_cotizacion",
            "id_lista",
            "esquema",
            "id_asiento",
            "id_ruta",
            "id_despacho",
            "id_orden_compra",
            "id_requisicion",
            "id_solicitud",
            "id_oferta",
            "id_recepcion",
            "id_factura_compra",
            "id_costo_destino",
            "id_nomina",
            "id_proceso_nomina",
            "id_proceso_extrasalarial",
            "id_empleado",
            "id_horario",
            "id_ticket",
            "id_documento",
            "caja_fisica",
            "caja",
            "plantilla_maestro",
            "id_acuerdo",
            "id_lote",
            "id_venta_fraccionada",
            "id_instancia",
        ):
            parent = getattr(obj, parent_attr, None)
            if parent is not None:
                found = HasGranularAccess._resolver_empresa_objeto(parent, _depth=_depth + 1)
                if found is not None:
                    return found
        return None

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False

        _exigir_mfa_enrolado_si_aplica(request)

        # Tokens máquina-a-máquina validan sus propios scopes granulares.
        if getattr(user, "capability_token", None) is not None:
            return True

        modulo = self._resolver_modulo(view)
        if not modulo:
            return True

        import uuid
        from collections.abc import Mapping

        from rest_framework.exceptions import ValidationError

        from apps.core.services_rbac import AMBITOS_RBAC, _es_admin_total, verificar_acceso
        from apps.core.views import get_empresas_visible

        if _es_admin_total(request.user):
            return True

        query_params = getattr(request, "query_params", getattr(request, "GET", {}))
        req_data = getattr(request, "data", None)
        empresas = get_empresas_visible(request.user)
        header_empresa = request.headers.get("X-Empresa-ID")
        qp_field = (
            "id_empresa"
            if query_params.get("id_empresa") not in (None, "")
            else ("empresa" if query_params.get("empresa") not in (None, "") else "empresa_id")
        )
        qp_empresa = query_params.get(qp_field)
        body_empresa = None
        if isinstance(req_data, Mapping):
            body_empresa = req_data.get("id_empresa") or req_data.get("empresa") or req_data.get("empresa_id")
        is_safe_method = request.method in permissions.SAFE_METHODS

        empresas_a_validar = []
        if header_empresa:
            try:
                empresa_uuid = str(uuid.UUID(str(header_empresa).strip()))
            except (ValueError, TypeError):
                return False
            empresa_hdr = empresas.filter(pk=empresa_uuid).first()
            if empresa_hdr is None:
                return False
            empresas_a_validar.append(empresa_hdr)

            if qp_empresa not in (None, ""):
                try:
                    qp_uuid = str(uuid.UUID(str(qp_empresa).strip()))
                except (ValueError, TypeError) as exc:
                    raise ValidationError({qp_field: "Identificador de empresa inválido."}) from exc
                empresa_qp = empresas.filter(pk=qp_uuid).first()
                if empresa_qp is None:
                    if not is_safe_method:
                        return False
                elif empresa_qp.pk != empresa_hdr.pk:
                    empresas_a_validar.append(empresa_qp)

            # En peticiones con cabecera Y body id_empresa, validar también la del cuerpo (anti-bypass multi-empresa).
            if body_empresa not in (None, ""):
                try:
                    body_uuid = str(uuid.UUID(str(body_empresa).strip()))
                except (ValueError, TypeError):
                    self.message = "Identificador de empresa inválido en el cuerpo."
                    return False
                empresa_body = empresas.filter(pk=body_uuid).first()
                if empresa_body is None:
                    return False
                if all(e.pk != empresa_body.pk for e in empresas_a_validar):
                    empresas_a_validar.append(empresa_body)
        elif qp_empresa:
            if "\x00" in str(qp_empresa):
                raise ValidationError({qp_field: "Identificador de empresa inválido."})
            qp_uuid = None
            try:
                qp_uuid = str(uuid.UUID(str(qp_empresa).strip()))
            except (ValueError, TypeError) as exc:
                if is_safe_method and not getattr(view, "not_found_on_invalid_empresa_id", False):
                    raise ValidationError({qp_field: "Identificador de empresa inválido."}) from exc
            empresa_qp = empresas.filter(pk=qp_uuid).first() if qp_uuid else None
            if empresa_qp is not None:
                empresas_a_validar.append(empresa_qp)
            elif qp_uuid is not None and not is_safe_method:
                return False
            else:
                # En GET ?id_empresa=<ajeno> (o POST con query param no-UUID irrelevante), validar RBAC
                # contra la empresa activa del usuario; el cuerpo / get_queryset() aplica su propia validación.
                empresa_fallback = empresas.first()
                if empresa_fallback is not None:
                    empresas_a_validar.append(empresa_fallback)

            if body_empresa not in (None, ""):
                try:
                    body_uuid = str(uuid.UUID(str(body_empresa).strip()))
                except (ValueError, TypeError):
                    self.message = "Identificador de empresa inválido en el cuerpo."
                    return False
                empresa_body = empresas.filter(pk=body_uuid).first()
                if empresa_body is None:
                    return False
                if all(e.pk != empresa_body.pk for e in empresas_a_validar):
                    empresas_a_validar.append(empresa_body)
        else:
            empresa_unica = None
            if body_empresa not in (None, ""):
                try:
                    body_uuid = str(uuid.UUID(str(body_empresa).strip()))
                except (ValueError, TypeError):
                    body_uuid = None
                if body_uuid:
                    empresa_unica = empresas.filter(pk=body_uuid).first()
            if empresa_unica is None:
                empresa_unica = empresas.first()
            if empresa_unica is not None:
                empresas_a_validar.append(empresa_unica)

        if not empresas_a_validar:
            if getattr(view, "rbac_modulo", None) or header_empresa or (qp_empresa and not is_safe_method):
                self.message = "No tiene una empresa activa asignada."
                return False
            return True

        accion, ambito, alcance_requerido = self._resolver_contexto_rbac(request, view)
        if ambito not in AMBITOS_RBAC:
            ambito = "AMBOS"

        for emp in empresas_a_validar:
            res = verificar_acceso(
                request.user,
                emp,
                modulo,
                accion,
                ambito=ambito,
                alcance_requerido=alcance_requerido,
            )
            request.rbac_resultado = res
            if not res["permitido"]:
                self.message = f"Acceso denegado ({res['codigo']})."
                return False
        return True

    def has_object_permission(self, request, view, obj):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False
        if getattr(user, "capability_token", None) is not None:
            return True
        modulo = self._resolver_modulo(view)
        if not modulo:
            return True

        from apps.core.services_rbac import AMBITOS_RBAC, _es_admin_total, verificar_acceso

        if _es_admin_total(request.user):
            return True

        empresa_obj = self._resolver_empresa_objeto(obj)
        if empresa_obj is None:
            return True

        accion, ambito, alcance_requerido = self._resolver_contexto_rbac(request, view)
        if ambito not in AMBITOS_RBAC:
            ambito = "AMBOS"

        res = verificar_acceso(
            request.user,
            empresa_obj,
            modulo,
            accion,
            ambito=ambito,
            alcance_requerido=alcance_requerido,
        )
        request.rbac_resultado = res
        if not res["permitido"]:
            self.message = f"Acceso denegado ({res['codigo']})."
        return bool(res["permitido"])


_CATALOGOS_MAESTROS_DEPENDIENTES: tuple[tuple[str, tuple[str, ...], frozenset[str]], ...] = (
    (
        "inventario",
        (
            "/api/inventario/productos/",
            "/api/inventario/categorias-producto/",
            "/api/inventario/unidades-medida/",
            "/api/inventario/variantes-producto/",
            "/api/almacenes/almacenes/",
        ),
        frozenset({"ventas", "flota", "despacho", "cobranza", "compras", "gastos", "manufactura", "costos"}),
    ),
    (
        "crm",
        ("/api/crm/clientes/",),
        frozenset({"ventas", "flota", "despacho", "cobranza", "connect", "servicio-cliente"}),
    ),
    (
        "finanzas",
        (
            "/api/finanzas/monedas",
            "/api/finanzas/metodos-pago",
            "/api/finanzas/tasas-cambio",
            "/api/finanzas/tipos-tasa-cambio",
        ),
        frozenset(
            {
                "ventas",
                "flota",
                "despacho",
                "cobranza",
                "compras",
                "gastos",
                "tesoreria",
                "banca-electronica",
                "contabilidad",
                "fiscal",
                "rrhh",
            }
        ),
    ),
    (
        "proveedores",
        ("/api/proveedores/",),
        frozenset({"compras", "gastos", "inventario", "flota"}),
    ),
    (
        "rrhh",
        ("/api/rrhh/empleados/",),
        frozenset({"ventas", "flota", "despacho", "control-asistencia", "tareas", "gastos"}),
    ),
    (
        "contabilidad",
        ("/api/contabilidad/centros-costo/",),
        frozenset({"ventas", "compras", "gastos", "flota", "rrhh", "manufactura"}),
    ),
)


def _permite_lectura_catalogo_maestro_por_dependencia(request, empresa, modulo: str) -> bool:
    """Permite GET/HEAD/OPTIONS a catálogos maestros referenciales si una micro-app dependiente está activa."""
    if request.method not in permissions.SAFE_METHODS:
        return False
    path = str(getattr(request, "path", "") or getattr(getattr(request, "_request", None), "path", ""))
    if not path:
        return False
    for mod_cat, prefijos, dependientes in _CATALOGOS_MAESTROS_DEPENDIENTES:
        if modulo == mod_cat and any(path.startswith(pref) for pref in prefijos):
            return any(empresa_tiene_modulo_activo(empresa, dep) for dep in dependientes)
    return False


class HasActiveModulePermission(permissions.BasePermission):
    """Bloquea con HTTP 403 (MODULO_NO_ACTIVO) si la micro-app no está activa para la empresa."""

    code = "MODULO_NO_ACTIVO"
    message = "El módulo solicitado no está activado para esta empresa."

    @staticmethod
    def _resolver_modulo(view) -> str | None:
        from apps.core.services_onboarding import normalizar_slug_modulo

        if getattr(view, "module_exempt", False):
            return None
        explicit = (
            getattr(view, "modulo_activo", None)
            or getattr(view, "modulo_requerido", None)
            or getattr(view, "micro_app_modulo", None)
        )
        if explicit:
            return normalizar_slug_modulo(explicit)
        qs = getattr(view, "queryset", None)
        model = qs.model if qs is not None else None
        if model is None:
            ser = getattr(view, "serializer_class", None)
            model = getattr(getattr(ser, "Meta", None), "model", None)
        if model is not None and model._meta.app_label in APP_LABEL_TO_MICRO_APP:
            return APP_LABEL_TO_MICRO_APP[model._meta.app_label]
        view_mod = getattr(view, "__module__", "")
        if view_mod.startswith("apps."):
            parts = view_mod.split(".")
            if len(parts) >= 2 and parts[1] in APP_LABEL_TO_MICRO_APP:
                return APP_LABEL_TO_MICRO_APP[parts[1]]
        rbac_mod = getattr(view, "rbac_modulo", None)
        if rbac_mod:
            return normalizar_slug_modulo(rbac_mod)
        return None

    @staticmethod
    def _resolver_empresas_request(request) -> list:
        import uuid
        from collections.abc import Mapping
        from typing import Any

        from apps.core.views import get_empresas_visible

        user = getattr(request, "user", None)
        if user is None or not getattr(user, "is_authenticated", False):
            return []
        cap_token = getattr(user, "capability_token", None)
        if cap_token is not None and getattr(cap_token, "empresa", None) is not None:
            return [cap_token.empresa]

        empresas = get_empresas_visible(user)
        headers = getattr(request, "headers", {}) or {}
        query_params = getattr(request, "query_params", getattr(request, "GET", {})) or {}
        req_data = getattr(request, "data", None)
        header_empresa = headers.get("X-Empresa-ID")
        qp_empresa = query_params.get("id_empresa") or query_params.get("empresa") or query_params.get("empresa_id")
        body_empresa = (
            (req_data.get("id_empresa") or req_data.get("empresa") or req_data.get("empresa_id"))
            if isinstance(req_data, Mapping)
            else None
        )

        encontradas: list[Any] = []
        for raw_id in (header_empresa, qp_empresa, body_empresa):
            if raw_id in (None, ""):
                continue
            try:
                emp_uuid = str(uuid.UUID(str(raw_id).strip()))
            except (ValueError, TypeError):
                continue
            emp = empresas.filter(pk=emp_uuid).first()
            if emp is not None and all(e.pk != emp.pk for e in encontradas):
                encontradas.append(emp)
        if not encontradas:
            primera = empresas.first()
            if primera is not None:
                encontradas.append(primera)
        return encontradas

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False

        _exigir_mfa_enrolado_si_aplica(request)

        modulo = self._resolver_modulo(view)
        if not modulo or modulo in _CORE_MICRO_APPS:
            return True

        from apps.core.services_onboarding import OPT_IN_MICRO_APPS

        empresas_a_validar = self._resolver_empresas_request(request)
        if not empresas_a_validar:
            if modulo in OPT_IN_MICRO_APPS:
                self.message = f"El módulo '{modulo}' requiere activación explícita para una empresa."
                return False
            return True

        for emp in empresas_a_validar:
            if not empresa_tiene_modulo_activo(emp, modulo):
                if _permite_lectura_catalogo_maestro_por_dependencia(request, emp, modulo):
                    continue
                self.message = f"El módulo '{modulo}' no está activado para la empresa '{emp}'."
                return False
        return True

    def has_object_permission(self, request, view, obj):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False

        modulo = self._resolver_modulo(view)
        if not modulo or modulo in _CORE_MICRO_APPS:
            return True

        empresa_obj = HasGranularAccess._resolver_empresa_objeto(obj)
        if empresa_obj is None:
            return True
        if not empresa_tiene_modulo_activo(empresa_obj, modulo):
            if _permite_lectura_catalogo_maestro_por_dependencia(request, empresa_obj, modulo):
                return True
            self.message = f"El módulo '{modulo}' no está activado para la empresa '{empresa_obj}'."
            return False
        return True
