import uuid
from contextvars import ContextVar

from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .models import Departamento, Dispositivo, Empresa, Permisos, Roles, Sucursal, UsuarioRoles, Usuarios
from .net_security import get_client_ip
from .pagination import OmniPageNumberPagination
from .permissions import (
    HasActiveModulePermission,
    HasGranularAccess,
    IsMfaEnrolledIfRequired,
    tiene_permiso_admin_empresa,
)
from .serializer_mixins import TenantFKScopeMixin
from .serializers import (
    DepartamentoSerializer,
    DispositivoSerializer,
    EmpresaSerializer,
    PermisosSerializer,
    RolesSerializer,
    SucursalSerializer,
    UsuarioRolesSerializer,
    UsuariosSerializer,
)


class NulSafeFilterMixin:
    """Rechaza bytes NUL en query params (``?search=``, ``?ordering=``, etc.) con HTTP 400."""

    def filter_queryset(self, queryset):
        request = getattr(self, "request", None)
        if request is not None:
            for key, values in request.query_params.lists():
                if "\x00" in str(key):
                    raise ValidationError({"error": "Parámetro de consulta inválido."})
                for val in values:
                    if isinstance(val, str) and "\x00" in val:
                        raise ValidationError({key: "Parámetro de consulta inválido."})
        return super().filter_queryset(queryset)


def validar_uuid_param(valor: str, campo: str) -> str:
    """Valida que un query param sea un UUID válido (sin NUL); si no, lanza ValidationError (400)."""
    if "\x00" in str(valor):
        raise ValidationError({campo: "Parámetro inválido."})
    limpio = str(valor).strip()
    try:
        return str(uuid.UUID(limpio))
    except (ValueError, TypeError) as exc:
        raise ValidationError({campo: f"'{valor}' no es un UUID válido."}) from exc


def filtrar_ambito_queryset(qs, request):
    """Filtra un queryset por ``?ambito=FISCAL|GERENCIAL`` respetando ``request.rbac_resultado['ambito_efectivo']``."""
    rbac_res = getattr(request, "rbac_resultado", None) or {}
    ambito_eff = rbac_res.get("ambito_efectivo")
    ambito = request.query_params.get("ambito")
    if ambito is None or ambito == "":
        if ambito_eff in ("FISCAL", "GERENCIAL"):
            return qs.filter(ambito=ambito_eff)
        return qs
    if "\x00" in str(ambito):
        raise ValidationError({"ambito": "Parámetro 'ambito' inválido."})
    val = str(ambito).strip().upper()
    if val not in ("FISCAL", "GERENCIAL"):
        raise ValidationError({"ambito": "El ámbito debe ser 'FISCAL' o 'GERENCIAL'."})
    if ambito_eff in ("FISCAL", "GERENCIAL") and val != ambito_eff:
        raise PermissionDenied("Acceso denegado (AMBITO_NO_AUTORIZADO).")
    return qs.filter(ambito=val)


_RBAC_OWNER_FIELDS = (
    "id_vendedor",
    "vendedor",
    "id_vendedor_asignado",
    "id_vendedor_reporta",
    "asignado_a",
    "id_usuario",
    "usuario",
    "creado_por",
    "id_usuario_registro",
    "id_usuario_creacion",
    "id_usuario_subida",
    "solicitado_por",
)


def _aplicar_filtros_rbac_queryset(request, queryset):
    """Aplica automáticamente restricciones de ``ambito_efectivo`` y ``alcance_efectivo`` sobre ``queryset``."""
    if request is None or queryset is None or getattr(queryset, "_rbac_filtered", False):
        return queryset
    rbac_res = getattr(request, "rbac_resultado", None)
    if not isinstance(rbac_res, dict):
        return queryset

    model = getattr(queryset, "model", None)
    if model is None:
        return queryset

    concrete_by_name = {f.name: f for f in model._meta.concrete_fields}
    ambito_eff = rbac_res.get("ambito_efectivo")
    if ambito_eff in ("FISCAL", "GERENCIAL") and "ambito" in concrete_by_name:
        queryset = queryset.filter(ambito=ambito_eff)

    alcance_eff = rbac_res.get("alcance_efectivo")
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False) and model is not Usuarios:
        if alcance_eff == "PROPIO":
            owner_fields = [
                fname
                for fname in _RBAC_OWNER_FIELDS
                if fname in concrete_by_name and getattr(concrete_by_name[fname], "related_model", None) is Usuarios
            ]
            if owner_fields:
                owner_q = Q()
                for fname in owner_fields:
                    owner_q |= Q(**{fname: user})
                queryset = queryset.filter(owner_q)
        elif alcance_eff in ("SUCURSAL", "ALMACEN"):
            suc_ids = set()
            if getattr(user, "id_sucursal_predeterminada_id", None):
                suc_ids.add(user.id_sucursal_predeterminada_id)
            if hasattr(user, "sucursales"):
                suc_ids.update(user.sucursales.values_list("id_sucursal", flat=True))
            if suc_ids:
                alm_fields: list[str] = []
                if alcance_eff == "ALMACEN":
                    from apps.almacenes.models import Almacen

                    alm_fields = [
                        fname
                        for fname in ("id_almacen", "almacen", "id_almacen_origen", "id_almacen_destino")
                        if fname in concrete_by_name
                        and getattr(concrete_by_name[fname], "related_model", None) is Almacen
                    ]
                suc_fields = [
                    fname
                    for fname in ("id_sucursal", "sucursal")
                    if fname in concrete_by_name
                    and getattr(concrete_by_name[fname], "related_model", None) is Sucursal
                ]
                if alcance_eff == "ALMACEN" and alm_fields:
                    alm_q = Q()
                    for fname in alm_fields:
                        alm_q |= Q(**{f"{fname}__id_sucursal_id__in": suc_ids})
                    queryset = queryset.filter(alm_q)
                elif suc_fields:
                    queryset = queryset.filter(**{f"{suc_fields[0]}_id__in": suc_ids})

    try:
        queryset._rbac_filtered = True
    except AttributeError:
        pass
    return queryset


def _aplicar_mascara_rbac_response(request, response):
    """Elimina recursivamente ``campos_ocultos`` del payload REST (incluyendo respuestas paginadas)."""
    if request is None or response is None:
        return response
    rbac_res = getattr(request, "rbac_resultado", None)
    if not isinstance(rbac_res, dict):
        return response
    campos_ocultos = rbac_res.get("campos_ocultos")
    if not campos_ocultos:
        return response
    data = getattr(response, "data", None)
    if isinstance(data, (dict, list)):
        from .services_rbac import enmascarar_campos_sensibles

        response.data = enmascarar_campos_sensibles(data, campos_ocultos)
    return response


class BaseModelViewSet(TenantFKScopeMixin, viewsets.ModelViewSet):
    """
    ViewSet base para CRUD genérico con paginación, búsqueda y permisos estándar.

    Todos los ViewSets del ERP deben heredar de este en lugar de
    ``viewsets.ModelViewSet`` directamente.

    Funcionalidades incluidas:
    - Autenticación requerida (IsAuthenticated)
    - Paginación con PageNumberPagination
    - Filtros de búsqueda y ordenamiento
    - Campos de búsqueda por defecto para modelos de empresa
    - SEC-M1: FKs writable acotadas a empresas visibles (TenantFKScopeMixin)
    """

    permission_classes = [
        permissions.IsAuthenticated,
        IsMfaEnrolledIfRequired,
        HasGranularAccess,
        HasActiveModulePermission,
    ]
    pagination_class: type[PageNumberPagination] | None = OmniPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    # Cada ViewSet declara sus propios campos reales de búsqueda; lista vacía evita FieldError 500.
    search_fields: list[str] = []
    # DRF acepta lista de campos o el literal "__all__"; las subclases sobreescriben con listas.
    ordering_fields: list[str] | str = "__all__"

    def _entidad_personalizacion_runtime(self) -> str:
        explicit = getattr(self, "personalizacion_entidad", None)
        if explicit:
            return str(explicit)
        qs = getattr(self, "queryset", None)
        if qs is not None and getattr(qs, "model", None) is not None:
            return qs.model.__name__
        ser = getattr(self, "serializer_class", None)
        model = getattr(getattr(ser, "Meta", None), "model", None)
        return model.__name__ if model is not None else ""

    def _empresa_personalizacion_runtime(self, serializer=None, instance=None):
        if serializer is not None and isinstance(getattr(serializer, "validated_data", None), dict):
            emp = serializer.validated_data.get("id_empresa") or serializer.validated_data.get("empresa")
            if emp is not None:
                return emp
        inst = instance or getattr(serializer, "instance", None)
        if inst is not None:
            emp = getattr(inst, "id_empresa", None) or getattr(inst, "empresa", None)
            if emp is not None:
                return emp
        req = getattr(self, "request", None)
        if req is not None and getattr(getattr(req, "user", None), "is_authenticated", False):
            try:
                return resolver_empresa_activa(req)
            except Exception:  # noqa: BLE001
                return get_empresa_primaria(req.user)
        return None

    def _aplicar_validacion_personalizacion_pre_save(self, serializer, *, instance=None) -> None:
        from apps.personalizacion.dsl import ENTIDADES_VALIDAS
        from apps.personalizacion.runtime import (
            PersonalizacionRuntimeMixin,
            evaluar_personalizacion_viewset_entrada,
        )

        if isinstance(serializer, PersonalizacionRuntimeMixin):
            return
        entidad = self._entidad_personalizacion_runtime()
        if not entidad or entidad not in ENTIDADES_VALIDAS:
            return
        empresa = self._empresa_personalizacion_runtime(serializer=serializer, instance=instance)
        if empresa is None:
            return
        evaluar_personalizacion_viewset_entrada(
            entidad_nombre=entidad,
            empresa=empresa,
            validated_data=serializer.validated_data,
            raw_data=getattr(self.request, "data", None),
            instance=instance,
        )

    def _disparar_conectores_personalizacion_post_save(self, serializer, evento_accion: str) -> None:
        from apps.personalizacion.dsl import ENTIDADES_VALIDAS, disparar_conectores, get_config_activa

        entidad = self._entidad_personalizacion_runtime()
        if not entidad or entidad not in ENTIDADES_VALIDAS:
            return
        inst = getattr(serializer, "instance", None)
        empresa = self._empresa_personalizacion_runtime(serializer=serializer, instance=inst)
        if empresa is None:
            return
        cfg = get_config_activa(empresa)
        if not cfg or not cfg.get("conectores"):
            return
        app_lbl = inst._meta.app_label if inst is not None else "core"
        evento = f"{app_lbl}.{entidad.lower()}.{evento_accion}"
        payload = dict(serializer.data) if isinstance(getattr(serializer, "data", None), dict) else {}
        if inst is not None and "id" not in payload:
            payload["id"] = str(inst.pk)
        disparar_conectores(evento, payload, empresa)

    def create(self, request, *args, **kwargs):
        from apps.personalizacion.dsl import ENTIDADES_VALIDAS

        if self._entidad_personalizacion_runtime() not in ENTIDADES_VALIDAS:
            return super().create(request, *args, **kwargs)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self._aplicar_validacion_personalizacion_pre_save(serializer)
        self.perform_create(serializer)
        self._disparar_conectores_personalizacion_post_save(serializer, "creado")
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        from apps.personalizacion.dsl import ENTIDADES_VALIDAS

        if self._entidad_personalizacion_runtime() not in ENTIDADES_VALIDAS:
            return super().update(request, *args, **kwargs)
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self._aplicar_validacion_personalizacion_pre_save(serializer, instance=instance)
        self.perform_update(serializer)
        if getattr(instance, "_prefetched_objects_cache", None):
            instance._prefetched_objects_cache = {}
        self._disparar_conectores_personalizacion_post_save(serializer, "actualizado")
        return Response(serializer.data)

    def get_queryset(self):
        return _aplicar_filtros_rbac_queryset(getattr(self, "request", None), super().get_queryset())

    def filter_queryset(self, queryset):
        queryset = _aplicar_filtros_rbac_queryset(getattr(self, "request", None), queryset)
        return super().filter_queryset(queryset)

    def finalize_response(self, request, response, *args, **kwargs):
        from apps.personalizacion.dsl import ENTIDADES_VALIDAS
        from apps.personalizacion.runtime import ocultar_campos_personalizados_data

        entidad = self._entidad_personalizacion_runtime()
        if entidad in ENTIDADES_VALIDAS and isinstance(getattr(response, "data", None), (dict, list)):
            empresa = self._empresa_personalizacion_runtime()
            if empresa is not None:
                response.data = ocultar_campos_personalizados_data(response.data, entidad, empresa)
        _aplicar_mascara_rbac_response(request, response)
        return super().finalize_response(request, response, *args, **kwargs)

    def paginate_queryset(self, queryset):
        # NEW-PAG-1: garantizar un orden determinístico antes de paginar.
        # Solo aplica si el queryset no trae ya un ordering (Meta.ordering u
        # order_by explícito), para no pisar ordenamientos intencionales.
        # uuid7/auto-id son cronológicos, así que ordenar por pk es estable.
        if queryset.ordered is False:
            queryset = queryset.order_by("pk")
        return super().paginate_queryset(queryset)


class BaseReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet base de solo lectura (sin POST/PUT/PATCH/DELETE) con RBAC estándar."""

    permission_classes = [
        permissions.IsAuthenticated,
        IsMfaEnrolledIfRequired,
        HasGranularAccess,
        HasActiveModulePermission,
    ]
    pagination_class: type[PageNumberPagination] | None = OmniPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields: list[str] = []
    ordering_fields: list[str] | str = "__all__"

    def get_queryset(self):
        return _aplicar_filtros_rbac_queryset(getattr(self, "request", None), super().get_queryset())

    def filter_queryset(self, queryset):
        queryset = _aplicar_filtros_rbac_queryset(getattr(self, "request", None), queryset)
        return super().filter_queryset(queryset)

    def finalize_response(self, request, response, *args, **kwargs):
        _aplicar_mascara_rbac_response(request, response)
        return super().finalize_response(request, response, *args, **kwargs)

    def paginate_queryset(self, queryset):
        if queryset.ordered is False:
            queryset = queryset.order_by("pk")
        return super().paginate_queryset(queryset)


class ActiveFilterMixin:
    """
    Mixin para ViewSets que soporten filtrado por ``activo``.

    Por defecto retorna SOLO registros activos (``activo=True``).
    Para incluir inactivos, pasar ``?incluir_inactivos=true`` en la query.

    Uso:
        class MiViewSet(ActiveFilterMixin, BaseModelViewSet):
            queryset = MiModelo.objects.all()
            serializer_class = MiSerializer

            def get_queryset(self):
                qs = super().get_queryset()   # aplica filtro activo
                return qs.filter(id_empresa__in=_empresas(self.request))

    El método ``get_queryset()`` de este mixin llama a ``super().get_queryset()``
    y aplica el filtro ``activo=True`` a menos que se pase ``?incluir_inactivos=true``.

    Nota: Para que funcione, el modelo subyacente debe tener el campo ``activo``.
    """

    def get_queryset(self):
        qs = super().get_queryset()
        incluir_inactivos = self.request.query_params.get("incluir_inactivos", "false")
        if incluir_inactivos.lower() not in ("true", "1", "yes"):
            qs = qs.filter(activo=True)
        return qs


class SoftDeleteModelMixin:
    """
    Mixin para ViewSets cuyos modelos usen ``SoftDeleteModel``.

    Sobreescribe ``perform_destroy()`` para hacer borrado lógico en lugar de
    físico. Si el modelo no tiene el método ``soft_delete()``, cae back al
    borrado físico estándar de Django.

    Adicionalmente expone dos acciones:
    - ``POST /{pk}/activar/``   — Reactiva un registro inactivo.
    - ``POST /{pk}/desactivar/`` — Desactiva (soft-delete) un registro activo.

    Uso:
        class MiViewSet(SoftDeleteModelMixin, ActiveFilterMixin, BaseModelViewSet):
            queryset = MiModelo.objects.all()
            ...
    """

    def perform_destroy(self, instance):
        """
        M-BUG-5 (R-CODE-6): borrado lógico únicamente. Si el modelo no soporta
        soft_delete, NO se hace hard delete silencioso (perdería historial/
        auditoría); se aborta con un error explícito. Este mixin solo debe
        mezclarse en ViewSets cuyos modelos extienden SoftDeleteModel.
        """
        if hasattr(instance, "soft_delete"):
            instance.soft_delete()
        else:
            from rest_framework.exceptions import APIException

            raise APIException(
                f"{instance.__class__.__name__} no soporta borrado lógico; "
                "el hard delete está deshabilitado (R-CODE-6)."
            )

    def _get_object_any_state(self):
        """
        Como get_object() pero sin el filtro activo=True.
        Necesario para /activar/ — el objeto está inactivo y no aparecería
        en el queryset normal filtrado por ActiveFilterMixin.
        """
        filter_kwargs = {self.lookup_field: self.kwargs[self.lookup_field]}
        obj = None

        # Intentar obtener el objeto en el queryset ya filtrado (activos)
        qs = self.get_queryset()
        try:
            obj = qs.get(**filter_kwargs)
        except qs.model.DoesNotExist:
            pass

        if obj is None:
            # No está en activos — buscar en inactivos con los mismos filtros de empresa.
            # Usamos una copia mutable del GET dict para no mutar el QueryDict original
            # (que es inmutable y causaría AttributeError en producción).

            original_get = self.request._request.GET
            mutable_get = original_get.copy()  # copy() retorna un QueryDict mutable
            mutable_get["incluir_inactivos"] = "true"
            self.request._request.GET = mutable_get
            try:
                qs_full = self.get_queryset()
                obj = qs_full.filter(activo=False).filter(**filter_kwargs).first()
            finally:
                self.request._request.GET = original_get  # siempre restaurar

        if obj is None:
            from rest_framework.exceptions import NotFound  # noqa: PLC0415

            raise NotFound()

        self.check_object_permissions(self.request, obj)
        return obj

    @action(detail=True, methods=["post"], url_path="activar")
    def activar(self, request, pk=None):
        """
        POST /{pk}/activar/
        Reactiva un registro que fue desactivado.
        Busca el objeto incluyendo inactivos (necesario para reactivar).
        """
        instance = self._get_object_any_state()
        if not hasattr(instance, "restore"):
            return Response(
                {"error": "Este modelo no soporta activación/desactivación."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if getattr(instance, "activo", True):
            return Response(
                {"error": "El registro ya está activo."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.restore()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], url_path="desactivar")
    def desactivar(self, request, pk=None):
        """
        POST /{pk}/desactivar/
        Desactiva (borrado lógico) un registro activo.
        """
        instance = self.get_object()
        if not hasattr(instance, "soft_delete"):
            return Response(
                {"error": "Este modelo no soporta activación/desactivación."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not getattr(instance, "activo", True):
            return Response(
                {"error": "El registro ya está inactivo."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.soft_delete()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


# --- Cache por ciclo de request + distribuido para get_empresas_visible ---
_empresas_visible_cache: ContextVar[dict | None] = ContextVar("omni_empresas_visible_cache", default=None)

CACHE_NS_EMPRESA_TREE = "core.empresa_tree"
CACHE_NS_USER_EMPRESAS = "core.user_empresas"


def iniciar_cache_empresas_visible():
    """Activa la memoización de ``get_empresas_visible`` durante un request."""
    return _empresas_visible_cache.set({})


def limpiar_cache_empresas_visible(token) -> None:
    """Restaura el estado previo del ``ContextVar`` al finalizar el request."""
    _empresas_visible_cache.reset(token)


def invalidar_cache_empresas_visible(user_pk=None, *, invalidate_tree: bool = False) -> None:
    """Invalida la memoización activa y la versión distribuida en ``CACHES``."""
    from .cache_utils import GLOBAL_TENANT_KEY, bump_namespace_version

    l1_cache = _empresas_visible_cache.get()
    if l1_cache is not None:
        l1_cache.clear()

    if invalidate_tree or user_pk is None:
        bump_namespace_version(CACHE_NS_EMPRESA_TREE, GLOBAL_TENANT_KEY)
    if user_pk is not None:
        bump_namespace_version(CACHE_NS_USER_EMPRESAS, f"user:{user_pk}")


def _puede_usar_cache_distribuida_empresas() -> bool:
    """Con RLS activo solo usa caché L2 bajo ``rls_bypass`` para evitar entradas parciales."""
    from django.conf import settings

    if not getattr(settings, "RLS_ENABLED", False):
        return True
    from . import rls

    bypass, _ = rls._get_current_context()
    return bypass == "on"


# --- Visibilidad recursiva (BFS por niveles, O(profundidad) queries) ---
def get_all_subsidiarias_ids(raiz_ids) -> set[uuid.UUID]:
    """Retorna los UUIDs de todas las subsidiarias descendientes vía BFS por niveles."""
    visitados: set[uuid.UUID] = set(raiz_ids)
    frontera: set[uuid.UUID] = set(raiz_ids)
    subsidiarias: set[uuid.UUID] = set()
    while frontera:
        hijas = set(Empresa.objects.filter(empresa_matriz_id__in=frontera).values_list("id_empresa", flat=True))
        nuevas = hijas - visitados
        if not nuevas:
            break
        subsidiarias.update(nuevas)
        visitados.update(nuevas)
        frontera = nuevas
    return subsidiarias


def get_all_subsidiarias(empresa):
    emp_id = getattr(empresa, "id_empresa", None) or getattr(empresa, "pk", empresa)
    if emp_id is None:
        return set()
    return get_all_subsidiarias_ids([emp_id])


def get_empresas_visible(user):
    if getattr(user, "es_superusuario_omni", False):
        return Empresa.objects.all()
    cap_token = getattr(user, "capability_token", None)
    if cap_token is not None:
        return Empresa.objects.filter(id_empresa=cap_token.empresa_id, activo=True)
    if not getattr(user, "is_authenticated", False) or not hasattr(user, "empresas"):
        return Empresa.objects.none()

    l1_cache = _empresas_visible_cache.get()
    user_pk = getattr(user, "pk", None)
    cache_key = ("user", user_pk) if l1_cache is not None and user_pk is not None else None
    if cache_key is not None and cache_key in l1_cache:
        ids_cached = l1_cache[cache_key]
        return Empresa.objects.filter(id_empresa__in=ids_cached) if ids_cached else Empresa.objects.none()

    def _compute_visible_ids() -> tuple[uuid.UUID, ...]:
        directas = tuple(user.empresas.values_list("id_empresa", flat=True))
        if not directas:
            return ()
        ids = set(directas)
        ids.update(get_all_subsidiarias_ids(directas))
        return tuple(ids)

    if user_pk is not None and _puede_usar_cache_distribuida_empresas():
        from .cache_utils import DEFAULT_CACHE_TIMEOUT, GLOBAL_TENANT_KEY, get_cached_or_set, get_namespace_version

        tree_version = get_namespace_version(CACHE_NS_EMPRESA_TREE, GLOBAL_TENANT_KEY)
        ids_tuple = get_cached_or_set(
            CACHE_NS_USER_EMPRESAS,
            f"user:{user_pk}",
            f"visible:tree-{tree_version}",
            _compute_visible_ids,
            timeout=DEFAULT_CACHE_TIMEOUT,
        )
    else:
        ids_tuple = _compute_visible_ids()

    if l1_cache is not None and cache_key is not None:
        l1_cache[cache_key] = ids_tuple
    return Empresa.objects.filter(id_empresa__in=ids_tuple) if ids_tuple else Empresa.objects.none()


def get_empresa_primaria(user):
    """Empresa por defecto del usuario para inyección en creaciones."""
    return get_empresas_visible(user).first()


def resolver_empresa_activa(request):
    """Resuelve la empresa activa respetando X-Empresa-ID / id_empresa / empresa / empresa_id visible o fallback."""
    from collections.abc import Mapping

    empresas = get_empresas_visible(request.user)
    header_id = request.headers.get("X-Empresa-ID")
    query_params = getattr(request, "query_params", getattr(request, "GET", {}))
    qp_field = None
    qp_id = None
    if hasattr(query_params, "get"):
        for cand in ("id_empresa", "empresa", "empresa_id"):
            val = query_params.get(cand)
            if val not in (None, ""):
                qp_field = cand
                qp_id = val
                break
    req_data = getattr(request, "data", None)
    body_field = None
    body_id = None
    if isinstance(req_data, Mapping):
        for cand in ("id_empresa", "empresa", "empresa_id"):
            val = req_data.get(cand)
            if val not in (None, ""):
                body_field = cand
                body_id = val
                break
    raw_id = header_id or body_id or qp_id
    if raw_id not in (None, ""):
        campo = "X-Empresa-ID" if header_id else (body_field or qp_field or "id_empresa")
        uid = validar_uuid_param(str(raw_id), campo)
        empresa = empresas.filter(pk=uid).first()
        if empresa is None:
            raise PermissionDenied("No tiene acceso a la empresa solicitada.")
        return empresa
    return get_empresa_primaria(request.user)


class EmpresaInjectMixin:
    """
    H-API-1/H-API-2: inyecta la empresa del usuario autenticado al crear, en
    vez de confiar en el ``id_empresa`` del payload (que permitiría crear
    registros en otra empresa). El serializer debe declarar ``id_empresa`` como
    read_only para que el valor del cliente se ignore por completo.

    ``empresa_field`` permite ajustar el nombre del campo FK a empresa.
    """

    empresa_field = "id_empresa"

    def perform_create(self, serializer):
        empresa = get_empresa_primaria(self.request.user)
        if empresa is None:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("El usuario no tiene empresa asignada.")
        serializer.save(**{self.empresa_field: empresa})


class SuperuserWriteMixin:
    """
    H-SEC-6: gate de escritura para catálogos GLOBALES (sin id_empresa o con
    filas globales id_empresa=None). Solo un superusuario Omni puede crear,
    modificar o eliminar; cualquier usuario autenticado puede leer.

    Para modelos con id_empresa nullable (p. ej. ParametroSistema), las filas
    de empresa las gestiona el tenant y solo las globales exigen superusuario:
    sobreescribir ``_es_fila_global``.
    """

    def _assert_superuser(self):
        if not getattr(self.request.user, "es_superusuario_omni", False):
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Solo un superusuario Omni puede modificar esta configuración global.")

    def _es_fila_global(self, instance_or_data) -> bool:
        return True  # por defecto el modelo entero es global

    def perform_create(self, serializer):
        if self._es_fila_global(serializer.validated_data):
            self._assert_superuser()
        serializer.save()

    def perform_update(self, serializer):
        if self._es_fila_global(serializer.instance):
            self._assert_superuser()
        merged_data = dict(serializer.validated_data)
        for tenant_field in ("id_empresa", "empresa"):
            if tenant_field not in merged_data and hasattr(serializer.instance, tenant_field):
                merged_data[tenant_field] = getattr(serializer.instance, tenant_field)
        if self._es_fila_global(merged_data):
            self._assert_superuser()
        serializer.save()

    def perform_destroy(self, instance):
        if self._es_fila_global(instance):
            self._assert_superuser()
        instance.delete()


class EmpresaViewSet(BaseModelViewSet):
    queryset = Empresa.objects.all()
    serializer_class = EmpresaSerializer
    search_fields = ["nombre_legal", "nombre_comercial", "identificador_fiscal", "email_contacto", "telefono"]

    def get_queryset(self):
        return get_empresas_visible(self.request.user)

    def perform_create(self, serializer):
        user = self.request.user
        if not (
            getattr(user, "es_superusuario_omni", False)
            or getattr(user, "is_superuser", False)
            or tiene_permiso_admin_empresa(user)
        ):
            raise PermissionDenied("Solo administradores pueden crear empresas.")
        empresa_matriz = serializer.validated_data.get("empresa_matriz")
        if empresa_matriz is not None and not (
            getattr(user, "es_superusuario_omni", False) or getattr(user, "is_superuser", False)
        ):
            if not tiene_permiso_admin_empresa(user, empresa_matriz):
                raise PermissionDenied("Debe ser administrador de la empresa matriz para crear una subsidiaria.")
        empresa = serializer.save()
        if not (getattr(user, "es_superusuario_omni", False) or getattr(user, "is_superuser", False)):
            user.empresas.add(empresa)
            invalidar_cache_empresas_visible(user.pk, invalidate_tree=True)

    def perform_update(self, serializer):
        if not tiene_permiso_admin_empresa(self.request.user, serializer.instance):
            raise PermissionDenied("Solo administradores de la empresa pueden modificarla.")
        serializer.save()

    def perform_destroy(self, instance):
        if not tiene_permiso_admin_empresa(self.request.user, instance):
            raise PermissionDenied("Solo administradores de la empresa pueden eliminarla.")
        instance.delete()

    @action(detail=True, methods=["get"], url_path="estado-onboarding")
    def estado_onboarding(self, request, pk=None):
        """GET /core/empresas/{id}/estado-onboarding/ — Estado de preparación Día 1 y micro-apps."""
        from .services_onboarding import obtener_estado_onboarding

        empresa = self.get_object()
        return Response(obtener_estado_onboarding(empresa))

    @action(detail=True, methods=["post"], url_path="inicializar-operacion")
    def inicializar_operacion(self, request, pk=None):
        """POST /core/empresas/{id}/inicializar-operacion/ — Siembra Plan de Cuentas, Diarios, Mapeos y micro-apps."""
        from .exceptions import domain_error_response
        from .serializers import InicializarOperacionInputSerializer
        from .services_onboarding import OnboardingError, inicializar_empresa_operativa

        empresa = self.get_object()
        if not tiene_permiso_admin_empresa(request.user, empresa):
            raise PermissionDenied("Solo administradores de la empresa pueden inicializar la operación.")
        inp = InicializarOperacionInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        try:
            estado = inicializar_empresa_operativa(empresa, actor=request.user, **inp.validated_data)
        except OnboardingError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(estado, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="onboarding-chat")
    def onboarding_chat(self, request, pk=None):
        """POST /core/empresas/{id}/onboarding-chat/ — Chat IA para configurar la empresa y sus micro-apps."""
        from .exceptions import domain_error_response
        from .serializers import OnboardingChatInputSerializer
        from .services_onboarding import OnboardingError, asistente_onboarding_chat

        empresa = self.get_object()
        if not tiene_permiso_admin_empresa(request.user, empresa):
            raise PermissionDenied("Solo administradores de la empresa pueden configurar la empresa.")
        inp = OnboardingChatInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        try:
            respuesta = asistente_onboarding_chat(
                empresa,
                mensajes=inp.validated_data["mensajes"],
                borrador_actual=inp.validated_data.get("borrador_actual"),
            )
        except OnboardingError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(respuesta, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="preview-membrete-pdf")
    def preview_membrete_pdf(self, request, pk=None):
        """GET /core/empresas/{id}/preview-membrete-pdf/ — Vista previa PDF del membrete corporativo."""
        from django.http import HttpResponse

        from .pdf_membrete import generar_pdf_prueba_membrete

        empresa = self.get_object()
        pdf_bytes = generar_pdf_prueba_membrete(empresa)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = 'inline; filename="membrete-empresa.pdf"'
        return response


def get_all_subsucursales_ids(raiz_ids) -> set[uuid.UUID]:
    """Retorna los UUIDs de todas las subsucursales descendientes vía BFS por niveles."""
    visitados: set[uuid.UUID] = set(raiz_ids)
    frontera: set[uuid.UUID] = set(raiz_ids)
    subsucursales: set[uuid.UUID] = set()
    while frontera:
        hijas = set(Sucursal.objects.filter(sucursal_matriz_id__in=frontera).values_list("id_sucursal", flat=True))
        nuevas = hijas - visitados
        if not nuevas:
            break
        subsucursales.update(nuevas)
        visitados.update(nuevas)
        frontera = nuevas
    return subsucursales


def get_all_subsucursales(sucursal):
    return get_all_subsucursales_ids([sucursal.id_sucursal])


def get_sucursales_visible(user):
    if getattr(user, "es_superusuario_omni", False):
        return Sucursal.objects.all()
    empresas = get_empresas_visible(user)
    ids = set(user.sucursales.values_list("id_sucursal", flat=True))
    ids.update(Sucursal.objects.filter(id_empresa__in=empresas).values_list("id_sucursal", flat=True))
    if ids:
        ids.update(get_all_subsucursales_ids(ids))
    return Sucursal.objects.filter(id_sucursal__in=ids) if ids else Sucursal.objects.none()


class SucursalViewSet(BaseModelViewSet):
    queryset = Sucursal.objects.all()
    serializer_class = SucursalSerializer
    search_fields = ["nombre", "codigo_sucursal", "direccion", "telefono", "email_contacto"]

    def get_queryset(self):
        return get_sucursales_visible(self.request.user)


def get_all_subdepartamentos(dep):
    ids = set()

    def collect(d):
        for sub in d.subdepartamentos.all():
            if sub.id_departamento not in ids:
                ids.add(sub.id_departamento)
                collect(sub)

    collect(dep)
    return ids


def get_departamentos_visible(user):
    if getattr(user, "es_superusuario_omni", False):
        return Departamento.objects.all()
    empresas = get_empresas_visible(user)
    departamentos = Departamento.objects.filter(id_empresa__in=empresas)
    ids = set(departamentos.values_list("id_departamento", flat=True))
    for dep in departamentos:
        ids.update(get_all_subdepartamentos(dep))
    return Departamento.objects.filter(id_departamento__in=ids)


class DepartamentoViewSet(BaseModelViewSet):
    queryset = Departamento.objects.all()
    serializer_class = DepartamentoSerializer
    search_fields = ["nombre_departamento", "descripcion"]

    def get_queryset(self):
        return get_departamentos_visible(self.request.user)


class UsuariosViewSet(BaseModelViewSet):
    queryset = Usuarios.objects.all()
    serializer_class = UsuariosSerializer
    search_fields = ["username", "email", "first_name", "last_name"]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, "es_superusuario_omni", False) or getattr(user, "is_superuser", False):
            return Usuarios.objects.all()
        if tiene_permiso_admin_empresa(user):
            empresas = get_empresas_visible(user)
            return Usuarios.objects.filter(
                Q(empresas__in=empresas, es_superusuario_omni=False) | Q(id=user.id)
            ).distinct()
        return Usuarios.objects.filter(id=user.id)

    def _empresas_admin_ids(self, actor) -> set[uuid.UUID]:
        visibles = list(get_empresas_visible(actor))
        return {emp.pk for emp in visibles if tiene_permiso_admin_empresa(actor, emp)}

    def _resolver_empresas_usuario_payload(
        self, *, obligatoria: bool, permitir_vacia: bool = False
    ) -> list[Empresa] | None:
        user = self.request.user
        data = self.request.data if isinstance(self.request.data, dict) else {}
        visibles = get_empresas_visible(user)
        raw_ids: list[str] | None = None

        if "empresas_ids" in data:
            raw_list = data.get("empresas_ids")
            if not isinstance(raw_list, list) or (not raw_list and not permitir_vacia):
                raise ValidationError({"empresas_ids": "Debe indicar una lista no vacía de empresas."})
            raw_ids = [validar_uuid_param(str(eid), "empresas_ids") for eid in raw_list]
        elif "empresas" in data and isinstance(data.get("empresas"), list):
            raw_emp_list = data.get("empresas")
            assert isinstance(raw_emp_list, list)
            if not raw_emp_list and not permitir_vacia:
                raise ValidationError({"empresas": "Debe indicar al menos una empresa válida."})
            raw_ids = [validar_uuid_param(str(eid), "empresas") for eid in raw_emp_list]
        elif data.get("id_empresa") or data.get("empresa_id"):
            raw_single = data.get("id_empresa") or data.get("empresa_id")
            raw_ids = [validar_uuid_param(str(raw_single), "id_empresa")]
        elif obligatoria and self.request.headers.get("X-Empresa-ID"):
            raw_ids = [validar_uuid_param(str(self.request.headers.get("X-Empresa-ID")), "X-Empresa-ID")]

        if raw_ids is not None:
            resueltas: list[Empresa] = []
            for uid in dict.fromkeys(raw_ids):
                emp = visibles.filter(pk=uid).first()
                if emp is None or not tiene_permiso_admin_empresa(user, emp):
                    raise PermissionDenied("No tiene permisos de administrador sobre la empresa indicada.")
                resueltas.append(emp)
            return resueltas

        if not obligatoria:
            return None

        primaria = get_empresa_primaria(user)
        if primaria is None or not tiene_permiso_admin_empresa(user, primaria):
            raise PermissionDenied("No tiene una empresa activa donde administrar usuarios.")
        return [primaria]

    def _es_usuario_compartido_fuera_alcance(self, actor, target_user: Usuarios) -> bool:
        if getattr(actor, "es_superusuario_omni", False) or getattr(actor, "is_superuser", False):
            return False
        admin_ids = self._empresas_admin_ids(actor)
        target_ids = set(target_user.empresas.values_list("id_empresa", flat=True))
        return bool(target_ids and not target_ids.issubset(admin_ids))

    def _assert_puede_gestionar_usuario(self, target_user: Usuarios, *, permitir_auto: bool = False) -> None:
        actor = self.request.user
        if getattr(target_user, "es_superusuario_omni", False) and not getattr(actor, "es_superusuario_omni", False):
            raise PermissionDenied("Solo un superusuario Omni puede gestionar otro superusuario Omni.")
        if target_user.pk == actor.pk and permitir_auto:
            return
        if getattr(actor, "es_superusuario_omni", False) or getattr(actor, "is_superuser", False):
            return
        empresas_target = list(target_user.empresas.all())
        if not empresas_target:
            if not tiene_permiso_admin_empresa(actor):
                raise PermissionDenied("Solo administradores pueden gestionar usuarios.")
            return
        if not any(tiene_permiso_admin_empresa(actor, emp) for emp in empresas_target):
            raise PermissionDenied("Solo administradores de la empresa del usuario pueden realizar esta operación.")

    def perform_create(self, serializer):
        if not tiene_permiso_admin_empresa(self.request.user):
            raise PermissionDenied("Solo administradores de la empresa pueden crear usuarios.")
        empresas_asignar = self._resolver_empresas_usuario_payload(obligatoria=True)
        nuevo = serializer.save()
        if empresas_asignar:
            nuevo.empresas.add(*empresas_asignar)
            invalidar_cache_empresas_visible(nuevo.pk)

    def perform_update(self, serializer):
        target = serializer.instance
        actor = self.request.user
        es_self = target.pk == actor.pk
        es_omni = getattr(actor, "es_superusuario_omni", False) or getattr(actor, "is_superuser", False)
        es_admin = es_omni or tiene_permiso_admin_empresa(actor)

        if not es_self and not es_admin:
            raise PermissionDenied("Solo administradores pueden modificar otros usuarios.")
        if not es_self:
            self._assert_puede_gestionar_usuario(target)
        elif not es_admin:
            # Usuario no-admin editando su propio perfil no puede activar/desactivar su cuenta ni cambiar empresas.
            if "is_active" in serializer.validated_data:
                serializer.validated_data.pop("is_active")

        es_compartido = not es_self and self._es_usuario_compartido_fuera_alcance(actor, target)
        if es_compartido:
            campos_globales_prohibidos = []
            for campo_g in ("password", "username", "email", "is_active"):
                if campo_g in serializer.validated_data:
                    nuevo_val = serializer.validated_data.get(campo_g)
                    if campo_g == "password" or nuevo_val != getattr(target, campo_g, None):
                        campos_globales_prohibidos.append(campo_g)
            if campos_globales_prohibidos:
                raise PermissionDenied(
                    "No puede modificar credenciales globales ni estado activo de un usuario "
                    "compartido con otras empresas."
                )

        empresas_nuevas = self._resolver_empresas_usuario_payload(
            obligatoria=False,
            permitir_vacia=es_compartido,
        )
        if empresas_nuevas is not None and not es_admin:
            raise PermissionDenied("Solo administradores pueden reasignar empresas de un usuario.")
        actualizado = serializer.save()
        if empresas_nuevas is not None:
            if es_omni:
                actualizado.empresas.set(empresas_nuevas)
            else:
                admin_ids = self._empresas_admin_ids(actor)
                otras_empresas = [emp for emp in target.empresas.all() if emp.pk not in admin_ids]
                en_alcance = [emp for emp in empresas_nuevas if emp.pk in admin_ids]
                final_empresas = otras_empresas + [emp for emp in en_alcance if emp not in otras_empresas]
                if not final_empresas:
                    raise ValidationError({"empresas": "El usuario debe conservar al menos una empresa asignada."})
                actualizado.empresas.set(final_empresas)
            invalidar_cache_empresas_visible(actualizado.pk)

    def perform_destroy(self, instance):
        from .auth_views import revocar_tokens_usuario

        if instance.pk == self.request.user.pk:
            raise ValidationError({"detail": "No puede desactivar su propio usuario."})
        self._assert_puede_gestionar_usuario(instance)
        if self._es_usuario_compartido_fuera_alcance(self.request.user, instance):
            raise PermissionDenied(
                "No puede desactivar globalmente un usuario compartido con otras empresas; "
                "remueva únicamente la membresía de su empresa."
            )
        instance.is_active = False
        instance.save(update_fields=["is_active"])
        revocar_tokens_usuario(instance)

    @action(detail=True, methods=["post"], url_path="desactivar")
    def desactivar(self, request, pk=None):
        """Desactiva un usuario de la empresa (solo administradores del tenant)."""
        from .auth_views import revocar_tokens_usuario

        instance = self.get_object()
        if instance.pk == request.user.pk:
            raise ValidationError({"detail": "No puede desactivar su propio usuario."})
        self._assert_puede_gestionar_usuario(instance)
        if self._es_usuario_compartido_fuera_alcance(request.user, instance):
            raise PermissionDenied(
                "No puede desactivar globalmente un usuario compartido con otras empresas; "
                "remueva únicamente la membresía de su empresa."
            )
        if not instance.is_active:
            return Response({"error": "El usuario ya está inactivo."}, status=status.HTTP_400_BAD_REQUEST)
        instance.is_active = False
        instance.save(update_fields=["is_active"])
        revocar_tokens_usuario(instance)
        return Response(self.get_serializer(instance).data)

    @action(detail=True, methods=["post"], url_path="activar")
    def activar(self, request, pk=None):
        """Reactiva un usuario de la empresa (solo administradores del tenant)."""
        instance = self.get_object()
        self._assert_puede_gestionar_usuario(instance)
        if self._es_usuario_compartido_fuera_alcance(request.user, instance):
            raise PermissionDenied("No puede modificar el estado global de un usuario compartido con otras empresas.")
        if instance.is_active:
            return Response({"error": "El usuario ya está activo."}, status=status.HTTP_400_BAD_REQUEST)
        instance.is_active = True
        instance.save(update_fields=["is_active"])
        return Response(self.get_serializer(instance).data)


class DispositivoViewSet(BaseModelViewSet):
    """
    ViewSet para gestión de dispositivos.
    Permite registrar, consultar y gestionar dispositivos asociados a usuarios.
    """

    queryset = Dispositivo.objects.all()
    serializer_class = DispositivoSerializer
    search_fields = ["fingerprint", "nombre_dispositivo", "user_agent", "ip_address"]
    ordering_fields = ["fecha_registro", "ultimo_login", "nombre_dispositivo"]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, "es_superusuario_omni", False):
            # Superusuarios ven todos los dispositivos
            return Dispositivo.objects.all()
        else:
            # Usuarios normales solo ven dispositivos que crearon
            return Dispositivo.objects.filter(creado_por=user)

    def perform_create(self, serializer):
        # Asegurar que el dispositivo se crea para el usuario autenticado
        serializer.save(creado_por=self.request.user)


class RolesViewSet(SoftDeleteModelMixin, ActiveFilterMixin, BaseModelViewSet):
    """
    ViewSet para gestión de Roles.

    Endpoints:
      GET    /api/core/roles/               — listar roles activos (R-CODE-1)
      POST   /api/core/roles/               — crear rol
      GET    /api/core/roles/{pk}/          — detalle
      PATCH  /api/core/roles/{pk}/          — actualizar
      DELETE /api/core/roles/{pk}/          — soft-delete (activo=False)
      POST   /api/core/roles/{pk}/activar/  — reactivar
      POST   /api/core/roles/{pk}/desactivar/ — desactivar
    """

    queryset = Roles.objects.all()
    serializer_class = RolesSerializer
    search_fields = ["nombre_rol", "descripcion"]
    ordering_fields = ["nombre_rol", "fecha_creacion"]
    ordering = ["nombre_rol"]

    def get_queryset(self):
        qs = super().get_queryset()  # aplica filtro activo=True de ActiveFilterMixin
        empresas = get_empresas_visible(self.request.user)
        return qs.filter(id_empresa__in=empresas)

    def _assert_admin_rol(self, empresa=None):
        user = self.request.user
        if empresa is None:
            if not (getattr(user, "es_superusuario_omni", False) or getattr(user, "is_superuser", False)):
                raise PermissionDenied("Solo un superusuario Omni puede modificar roles globales.")
            return
        if not tiene_permiso_admin_empresa(user, empresa):
            raise PermissionDenied("Solo administradores de la empresa pueden modificar roles.")

    def perform_create(self, serializer):
        empresa = serializer.validated_data.get("id_empresa")
        if empresa is None:
            user = self.request.user
            if getattr(user, "es_superusuario_omni", False) or getattr(user, "is_superuser", False):
                serializer.save()
                return
            empresa = get_empresa_primaria(user)
            if empresa is None:
                raise PermissionDenied("No tiene una empresa asignada.")
            self._assert_admin_rol(empresa)
            serializer.save(id_empresa=empresa)
            return
        self._assert_admin_rol(empresa)
        serializer.save()

    def perform_update(self, serializer):
        self._assert_admin_rol(serializer.instance.id_empresa)
        nueva_empresa = serializer.validated_data.get("id_empresa", serializer.instance.id_empresa)
        self._assert_admin_rol(nueva_empresa)
        serializer.save()

    def perform_destroy(self, instance):
        self._assert_admin_rol(instance.id_empresa)
        super().perform_destroy(instance)

    @action(detail=True, methods=["post"], url_path="activar")
    def activar(self, request, pk=None):
        instance = self._get_object_any_state()
        if request is not None:
            self._assert_admin_rol(getattr(instance, "id_empresa", None))
        return super().activar(request, pk=pk)

    @action(detail=True, methods=["post"], url_path="desactivar")
    def desactivar(self, request, pk=None):
        instance = self.get_object()
        if request is not None:
            self._assert_admin_rol(getattr(instance, "id_empresa", None))
        return super().desactivar(request, pk=pk)

    @action(detail=True, methods=["get", "put"], url_path="matriz-acceso")
    def matriz_acceso(self, request, pk=None):
        """Obtiene o reemplaza atómicamente la matriz RBAC/ABAC del rol."""
        from django.core.exceptions import ValidationError as DjangoValidationError

        from .exceptions import domain_error_response
        from .models import PoliticaAccesoRol, RolPermisos
        from .serializers import GuardarMatrizAccesoInputSerializer, PoliticaAccesoRolSerializer
        from .services_rbac import guardar_matriz_rol, obtener_catalogo_rbac

        rol = self.get_object()
        if request.method == "GET":
            empresa = rol.id_empresa or _resolver_empresa_rbac(request.user, request.query_params.get("id_empresa"))
            qs = PoliticaAccesoRol.objects.filter(id_empresa=empresa, id_rol=rol, activo=True).order_by(
                "modulo", "accion"
            )
            permisos_ids = list(RolPermisos.objects.filter(id_rol=rol).values_list("id_permiso_id", flat=True))
            return Response(
                {
                    "id_rol": str(rol.pk),
                    "nombre_rol": rol.nombre_rol,
                    "id_empresa": str(empresa.pk),
                    "politicas": PoliticaAccesoRolSerializer(qs, many=True).data,
                    "permisos_asignados": [str(pid) for pid in permisos_ids],
                    "catalogo": obtener_catalogo_rbac(),
                }
            )

        _assert_admin_rbac(request.user, rol.id_empresa)
        inp = GuardarMatrizAccesoInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        req_emp_id = inp.validated_data.get("id_empresa")
        if rol.id_empresa_id is not None and req_emp_id and str(req_emp_id) != str(rol.id_empresa_id):
            raise ValidationError({"id_empresa": "El rol pertenece a otra empresa."})
        empresa = rol.id_empresa or _resolver_empresa_rbac(request.user, req_emp_id)
        try:
            creadas = guardar_matriz_rol(
                rol,
                empresa,
                inp.validated_data["politicas"],
                usuario=request.user,
                direccion_ip=_ip_cliente_rbac(request),
            )
        except (DjangoValidationError, ValueError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "id_rol": str(rol.pk),
                "id_empresa": str(empresa.pk),
                "politicas": PoliticaAccesoRolSerializer(creadas, many=True).data,
            }
        )

    @action(detail=True, methods=["post"], url_path="aplicar-plantilla")
    def aplicar_plantilla(self, request, pk=None):
        """Aplica una plantilla predefinida (CONTADOR_FISCAL, VENDEDOR, ALMACENISTA, GERENTE_GENERAL)."""
        from django.core.exceptions import ValidationError as DjangoValidationError

        from .exceptions import domain_error_response
        from .serializers import AplicarPlantillaInputSerializer, PoliticaAccesoRolSerializer
        from .services_rbac import aplicar_plantilla_rol

        rol = self.get_object()
        _assert_admin_rbac(request.user, rol.id_empresa)
        inp = AplicarPlantillaInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        req_emp_id = inp.validated_data.get("id_empresa")
        if rol.id_empresa_id is not None and req_emp_id and str(req_emp_id) != str(rol.id_empresa_id):
            raise ValidationError({"id_empresa": "El rol pertenece a otra empresa."})
        empresa = rol.id_empresa or _resolver_empresa_rbac(request.user, req_emp_id)
        try:
            creadas = aplicar_plantilla_rol(
                rol,
                empresa,
                inp.validated_data["codigo_plantilla"],
                usuario=request.user,
                direccion_ip=_ip_cliente_rbac(request),
            )
        except (DjangoValidationError, ValueError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "id_rol": str(rol.pk),
                "id_empresa": str(empresa.pk),
                "codigo_plantilla": inp.validated_data["codigo_plantilla"].strip().upper(),
                "politicas": PoliticaAccesoRolSerializer(creadas, many=True).data,
            }
        )

    @action(detail=True, methods=["post"], url_path="asignar-permisos")
    def asignar_permisos(self, request, pk=None):
        """Sincroniza los permisos globales (`RolPermisos`) asignados al rol."""
        from django.db import transaction

        from .models import RegistroAuditoria, RolPermisos
        from .serializers import AsignarPermisosRolInputSerializer

        rol = self.get_object()
        _assert_admin_rbac(request.user, rol.id_empresa)
        inp = AsignarPermisosRolInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        ids = list(dict.fromkeys(inp.validated_data["permisos_ids"]))
        permisos_qs = list(Permisos.objects.filter(activo=True, id_permiso__in=ids))
        if len(permisos_qs) != len(ids):
            raise ValidationError({"permisos_ids": "Uno o más permisos no existen o están inactivos."})

        empresa = rol.id_empresa or _resolver_empresa_rbac(request.user)
        with transaction.atomic():
            RolPermisos.objects.filter(id_rol=rol).delete()
            if permisos_qs:
                RolPermisos.objects.bulk_create([RolPermisos(id_rol=rol, id_permiso=p) for p in permisos_qs])
            RegistroAuditoria.objects.create(
                id_empresa=empresa,
                id_usuario=request.user,
                tipo_evento="ACTUALIZAR",
                modulo_afectado="core",
                nombre_modelo_afectado="RolPermisos",
                id_registro_afectado=str(rol.pk),
                descripcion_accion=f"Sincronización de permisos del rol '{rol.nombre_rol}' ({len(ids)}).",
                cambios_json={"id_rol": str(rol.pk), "permisos_ids": [str(x) for x in ids]},
                direccion_ip=_ip_cliente_rbac(request),
                resultado_evento="EXITO",
            )
        return Response({"id_rol": str(rol.pk), "permisos_ids": [str(x) for x in ids]})


class PermisosViewSet(SoftDeleteModelMixin, ActiveFilterMixin, BaseModelViewSet):
    """
    ViewSet para gestión de Permisos del sistema.

    Los permisos son globales (no por empresa), por lo que solo
    superusuarios Omni deben poder crearlos o eliminarlos.
    """

    rbac_exempt = True
    queryset = Permisos.objects.all()
    serializer_class = PermisosSerializer
    search_fields = ["codigo_permiso", "nombre_permiso", "modulo"]
    ordering_fields = ["codigo_permiso", "modulo", "fecha_creacion"]
    ordering = ["modulo", "codigo_permiso"]

    def get_queryset(self):
        return super().get_queryset()  # solo filtro activo, no por empresa

    # H-SEC-7: los permisos son un catálogo global. Solo un superusuario Omni
    # puede crearlos, modificarlos o eliminarlos.
    def _assert_superuser(self):
        if not getattr(self.request.user, "es_superusuario_omni", False):
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Solo un superusuario Omni puede modificar permisos globales.")

    def perform_create(self, serializer):
        self._assert_superuser()
        serializer.save()

    def perform_update(self, serializer):
        self._assert_superuser()
        serializer.save()

    def perform_destroy(self, instance):
        self._assert_superuser()
        super().perform_destroy(instance)

    @action(detail=True, methods=["post"])
    def activar(self, request, pk=None):
        """Reactiva un permiso global del sistema (solo superusuario Omni)."""
        self._assert_superuser()
        return super().activar(request, pk=pk)

    @action(detail=True, methods=["post"])
    def desactivar(self, request, pk=None):
        """Desactiva lógicamente un permiso global del sistema (solo superusuario Omni)."""
        self._assert_superuser()
        return super().desactivar(request, pk=pk)


# ── ConfiguracionFlujoDocumentosViewSet ───────────────────────────────────────

from .models import ConfiguracionFlujoDocumentos, Contacto, Notificacion  # noqa: E402
from .serializers import (  # noqa: E402
    ConfiguracionFlujoDocumentosSerializer,
    ContactoSerializer,
    NotificacionSerializer,
)


class ConfiguracionFlujoDocumentosViewSet(ActiveFilterMixin, BaseModelViewSet):
    """
    CRUD de la configuración de flujo de documentos por empresa.

    Filtros disponibles:
      - ?tipo_documento=VENTAS|COMPRAS
      - ?empresa=<uuid>

    Cada empresa tiene hasta 8 registros (4 pasos ventas + 4 pasos compras).
    Si no existe un registro para un paso, la lógica de negocio asume 'obligatorio=True'.
    """

    queryset = ConfiguracionFlujoDocumentos.objects.select_related("id_empresa").order_by("tipo_documento", "orden")
    serializer_class = ConfiguracionFlujoDocumentosSerializer
    search_fields = []
    ordering_fields = ["tipo_documento", "paso", "orden"]

    def get_queryset(self):
        empresas = get_empresas_visible(self.request.user)
        qs = super().get_queryset().filter(id_empresa__in=empresas)
        tipo = self.request.query_params.get("tipo_documento")
        if tipo:
            qs = qs.filter(tipo_documento=tipo)
        return qs

    def perform_create(self, serializer):
        empresa = get_empresas_visible(self.request.user).first()
        if not empresa:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("El usuario no tiene empresa asignada.")
        serializer.save(id_empresa=empresa)


# ── ContactoViewSet ───────────────────────────────────────────────────────────


class ContactoViewSet(ActiveFilterMixin, BaseModelViewSet):
    """
    CRUD de Contactos unificados.
    Filtros disponibles: ?es_cliente=true, ?es_proveedor=true, ?es_empleado=true
    Búsqueda: ?search=<rif|nombre|email>
    """

    queryset = Contacto.objects.select_related("id_empresa", "lista_precio", "usuario").order_by("nombre")
    serializer_class = ContactoSerializer
    search_fields = ["nombre", "apellido", "nombre_comercial", "rif", "cedula", "email"]
    ordering_fields = ["nombre", "rif", "fecha_creacion"]

    def get_queryset(self):
        empresas = get_empresas_visible(self.request.user)
        qs = super().get_queryset().filter(id_empresa__in=empresas)
        for rol in ("es_cliente", "es_proveedor", "es_empleado", "es_usuario"):
            val = self.request.query_params.get(rol)
            if val is not None:
                qs = qs.filter(**{rol: val.lower() in ("true", "1", "yes")})
        for flag_fiscal in ("es_agente_retencion_iva", "es_agente_retencion_islr", "exento_islr"):
            val = self.request.query_params.get(flag_fiscal)
            if val is not None:
                qs = qs.filter(**{flag_fiscal: val.lower() in ("true", "1", "yes")})
        tipo_contrib = self.request.query_params.get("tipo_contribuyente")
        if tipo_contrib:
            limpio = str(tipo_contrib).replace("\x00", "").strip().upper()
            qs = qs.filter(tipo_contribuyente=limpio)
        return qs

    def perform_create(self, serializer):
        empresa = get_empresas_visible(self.request.user).first()
        if not empresa:
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("El usuario no tiene empresa asignada.")
        serializer.save(id_empresa=empresa)


# ── NotificacionViewSet ───────────────────────────────────────────────────────


class NotificacionViewSet(BaseModelViewSet):
    """
    CRUD de Notificaciones in-app.

    Filtra por empresa y usuario del autenticado.
    Incluye acciones: marcar_leida, marcar_todas_leidas, no_leidas.
    """

    rbac_exempt = True
    queryset = Notificacion.objects.all()
    serializer_class = NotificacionSerializer
    filterset_fields = ["leida", "tipo", "id_empresa", "id_usuario"]
    search_fields = ["titulo", "mensaje"]
    ordering_fields = ["fecha_creacion", "leida"]
    ordering = ["-fecha_creacion"]

    def get_queryset(self):
        # R-CODE-1: filtrar por empresa y usuario (o broadcast id_usuario=None)
        from django.db import models as django_models

        empresas = get_empresas_visible(self.request.user)
        usuario = self.request.user
        return Notificacion.objects.filter(id_empresa__in=empresas).filter(
            django_models.Q(id_usuario=usuario) | django_models.Q(id_usuario__isnull=True)
        )

    @action(detail=True, methods=["post"])
    def marcar_leida(self, request, pk=None):
        """Marca una notificación como leída."""
        notificacion = self.get_object()
        notificacion.marcar_leida()  # usa el método del modelo que actualiza fecha_lectura
        serializer = self.get_serializer(notificacion)
        return Response(serializer.data)

    @action(detail=False, methods=["post"])
    def marcar_todas_leidas(self, request):
        """Marca todas las notificaciones no leídas del usuario como leídas."""
        count = self.get_queryset().filter(leida=False).update(leida=True)
        return Response({"marcadas_leidas": count})

    @action(detail=False, methods=["get"])
    def no_leidas(self, request):
        """Obtiene conteo y listado de notificaciones no leídas."""
        qs = self.get_queryset().filter(leida=False)
        serializer = self.get_serializer(qs, many=True)
        return Response({"count": qs.count(), "notificaciones": serializer.data})


# ── Access Studio: RBAC / ABAC Granular (Plan 09 Fase 7.1) ─────────────────────


def _assert_admin_rbac(user, empresa=None):
    if not tiene_permiso_admin_empresa(user, empresa):
        raise PermissionDenied("Solo administradores pueden modificar políticas o permisos de acceso.")


def _resolver_empresa_rbac(user, empresa_id=None):
    empresas = get_empresas_visible(user)
    if empresa_id:
        uid = validar_uuid_param(str(empresa_id), "id_empresa")
        empresa = empresas.filter(pk=uid).first()
        if empresa is None:
            raise ValidationError({"id_empresa": "Empresa no encontrada o sin acceso."})
        return empresa
    empresa = empresas.first()
    if empresa is None:
        raise ValidationError({"id_empresa": "No tiene una empresa activa asignada."})
    return empresa


def _ip_cliente_rbac(request):
    return get_client_ip(request) or None


from .models import PoliticaAccesoRol  # noqa: E402
from .serializers import PoliticaAccesoRolSerializer  # noqa: E402


class PoliticaAccesoRolViewSet(NulSafeFilterMixin, SoftDeleteModelMixin, ActiveFilterMixin, BaseModelViewSet):
    """CRUD y motor de evaluación de políticas granulares RBAC/ABAC por rol y empresa."""

    rbac_exempt = True
    queryset = PoliticaAccesoRol.objects.all()
    serializer_class = PoliticaAccesoRolSerializer
    search_fields = ["modulo", "accion", "id_rol__nombre_rol"]
    ordering_fields = ["modulo", "accion", "fecha_creacion"]
    ordering = ["modulo", "accion"]

    def get_queryset(self):
        qs = super().get_queryset()
        empresas = get_empresas_visible(self.request.user)
        qs = qs.filter(id_empresa__in=empresas)
        id_rol = self.request.query_params.get("id_rol")
        if id_rol:
            qs = qs.filter(id_rol_id=validar_uuid_param(id_rol, "id_rol"))
        modulo = self.request.query_params.get("modulo")
        if modulo:
            if "\x00" in str(modulo):
                raise ValidationError({"modulo": "Parámetro inválido."})
            qs = qs.filter(modulo=str(modulo).strip().lower())
        ambito = self.request.query_params.get("ambito")
        if ambito:
            if "\x00" in str(ambito):
                raise ValidationError({"ambito": "Parámetro inválido."})
            qs = qs.filter(ambito=str(ambito).strip().upper())
        return qs

    def perform_create(self, serializer):
        empresa = serializer.validated_data.get("id_empresa")
        _assert_admin_rbac(self.request.user, empresa)
        rol = serializer.validated_data.get("id_rol")
        if rol is not None and getattr(rol, "id_empresa", None) is not None:
            _assert_admin_rbac(self.request.user, rol.id_empresa)
        serializer.save()

    def perform_update(self, serializer):
        empresa_actual = serializer.instance.id_empresa
        _assert_admin_rbac(self.request.user, empresa_actual)
        nueva_empresa = serializer.validated_data.get("id_empresa", empresa_actual)
        if getattr(nueva_empresa, "pk", nueva_empresa) != getattr(empresa_actual, "pk", empresa_actual):
            _assert_admin_rbac(self.request.user, nueva_empresa)
        rol = serializer.validated_data.get("id_rol")
        if rol is not None and getattr(rol, "id_empresa", None) is not None:
            _assert_admin_rbac(self.request.user, rol.id_empresa)
        serializer.save()

    def perform_destroy(self, instance):
        _assert_admin_rbac(self.request.user, instance.id_empresa)
        super().perform_destroy(instance)

    @action(detail=True, methods=["post"])
    def activar(self, request, pk=None):
        """Reactiva una política de acceso (solo administradores)."""
        instance = self._get_object_any_state()
        _assert_admin_rbac(request.user, instance.id_empresa)
        return super().activar(request, pk=pk)

    @action(detail=True, methods=["post"])
    def desactivar(self, request, pk=None):
        """Desactiva lógicamente una política de acceso (solo administradores)."""
        instance = self.get_object()
        _assert_admin_rbac(request.user, instance.id_empresa)
        return super().desactivar(request, pk=pk)

    @action(detail=False, methods=["get"])
    def catalogo(self, request):
        """Devuelve módulos, acciones, ámbitos, alcances, campos sensibles y plantillas RBAC/ABAC."""
        from .services_rbac import obtener_catalogo_rbac

        return Response(obtener_catalogo_rbac())

    @action(detail=False, methods=["get"], url_path="mi-matriz")
    def mi_matriz(self, request):
        """Devuelve la matriz efectiva de acceso del usuario autenticado para su empresa activa."""
        from .services_rbac import obtener_matriz_acceso_usuario

        emp_id = request.query_params.get("id_empresa") or request.query_params.get("empresa")
        empresa = _resolver_empresa_rbac(request.user, emp_id)
        return Response(obtener_matriz_acceso_usuario(request.user, empresa))

    @action(detail=False, methods=["post"])
    def evaluar(self, request):
        """Evalúa acceso efectivo por Módulo × Acción × Ámbito × Alcance."""
        from .exceptions import domain_error_response
        from .serializers import EvaluarAccesoInputSerializer
        from .services_rbac import verificar_acceso

        inp = EvaluarAccesoInputSerializer(data=request.data)
        inp.is_valid(raise_exception=True)
        empresa = _resolver_empresa_rbac(request.user, inp.validated_data.get("id_empresa"))
        try:
            resultado = verificar_acceso(
                request.user,
                empresa,
                inp.validated_data["modulo"],
                inp.validated_data["accion"],
                ambito=inp.validated_data.get("ambito", "AMBOS"),
                alcance_requerido=inp.validated_data.get("alcance_requerido"),
            )
        except ValueError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST)
        return Response(resultado)


class UsuarioRolesViewSet(NulSafeFilterMixin, BaseModelViewSet):
    """
    Gestión de asignaciones Usuario-Rol acotada al tenant.

    Permite listar, asignar (POST) y revocar (DELETE) roles de usuarios de la
    propia empresa para administradores del tenant o superusuarios Omni.
    """

    http_method_names = ["get", "post", "delete", "head", "options"]
    queryset = UsuarioRoles.objects.select_related("id_usuario", "id_rol", "id_rol__id_empresa").all()
    serializer_class = UsuarioRolesSerializer
    search_fields = ["id_usuario__username", "id_usuario__email", "id_rol__nombre_rol"]
    ordering_fields = ["fecha_asignacion", "id_usuario__username", "id_rol__nombre_rol"]
    ordering = ["id_usuario__username", "id_rol__nombre_rol"]

    def check_permissions(self, request):
        super().check_permissions(request)
        if request.method in ("POST", "DELETE") and not tiene_permiso_admin_empresa(request.user):
            self.permission_denied(request, message="Solo administradores de la empresa pueden modificar roles.")

    def get_queryset(self):
        from .services_rbac import _es_admin_total

        user = self.request.user
        qs = super().get_queryset()
        if _es_admin_total(user):
            pass
        else:
            empresas = get_empresas_visible(user)
            empresas_admin_ids = [emp.pk for emp in empresas if tiene_permiso_admin_empresa(user, emp)]
            if not empresas_admin_ids:
                qs = qs.filter(id_usuario=user)
            else:
                qs = qs.filter(
                    Q(id_usuario=user)
                    | (
                        (
                            Q(id_rol__id_empresa_id__in=empresas_admin_ids)
                            | (Q(id_rol__id_empresa__isnull=True) & Q(id_usuario__empresas__in=empresas_admin_ids))
                        )
                        & Q(id_usuario__empresas__in=empresas_admin_ids)
                    )
                ).distinct()

        id_usuario = self.request.query_params.get("id_usuario")
        if id_usuario:
            qs = qs.filter(id_usuario_id=validar_uuid_param(id_usuario, "id_usuario"))
        id_rol = self.request.query_params.get("id_rol")
        if id_rol:
            qs = qs.filter(id_rol_id=validar_uuid_param(id_rol, "id_rol"))
        id_empresa = self.request.query_params.get("id_empresa")
        if id_empresa:
            qs = qs.filter(id_rol__id_empresa_id=validar_uuid_param(id_empresa, "id_empresa"))
        return qs

    def perform_create(self, serializer):
        caller = self.request.user
        usuario_target = serializer.validated_data["id_usuario"]
        rol_target = serializer.validated_data["id_rol"]
        es_omni = getattr(caller, "es_superusuario_omni", False) or getattr(caller, "is_superuser", False)

        if not es_omni:
            empresa_rol = rol_target.id_empresa
            if empresa_rol is None:
                raise PermissionDenied("Solo un superusuario Omni puede asignar roles globales.")
            if not tiene_permiso_admin_empresa(caller, empresa_rol):
                raise PermissionDenied("Solo administradores de la empresa pueden asignar roles.")
            if getattr(usuario_target, "es_superusuario_omni", False):
                raise PermissionDenied("No puede asignar roles a un superusuario Omni.")
            if not usuario_target.empresas.filter(pk=empresa_rol.pk).exists():
                raise ValidationError({"id_usuario": "El usuario no pertenece a la misma empresa que el rol."})

        if UsuarioRoles.objects.filter(id_usuario=usuario_target, id_rol=rol_target).exists():
            raise ValidationError({"detail": "El usuario ya tiene asignado ese rol."})
        serializer.save()

    def perform_destroy(self, instance):
        caller = self.request.user
        es_omni = getattr(caller, "es_superusuario_omni", False) or getattr(caller, "is_superuser", False)
        if not es_omni:
            empresa_rol = instance.id_rol.id_empresa
            if empresa_rol is None or not tiene_permiso_admin_empresa(caller, empresa_rol):
                raise PermissionDenied("Solo administradores de la empresa pueden revocar roles.")
            if getattr(instance.id_usuario, "es_superusuario_omni", False):
                raise PermissionDenied("No puede revocar roles de un superusuario Omni.")
            if not instance.id_usuario.empresas.filter(pk=empresa_rol.pk).exists():
                raise PermissionDenied("No tiene permiso sobre este usuario.")
        instance.delete()
