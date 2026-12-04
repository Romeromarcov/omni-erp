from rest_framework import serializers

from .models import Beneficio, BeneficioEmpleado, Cargo, Empleado, LicenciaEmpleado, TipoLicencia


class CargoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cargo
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id",
            "referencia_externa",
            "documento_json",
            "nombre",
            "descripcion",
            "activo",
            "empresa",
        ]


class EmpleadoSerializer(serializers.ModelSerializer):
    dias_vacaciones_disponibles = serializers.DecimalField(max_digits=7, decimal_places=2, read_only=True)

    class Meta:
        model = Empleado
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id",
            "referencia_externa",
            "documento_json",
            "nombre",
            "apellido",
            "cedula",
            "fecha_ingreso",
            "salario_mensual",
            "fecha_egreso",
            "motivo_egreso",
            "estado_laboral",
            "dias_vacaciones_acumulados",
            "dias_vacaciones_disfrutados",
            "dias_vacaciones_disponibles",
            "banco",
            "numero_cuenta",
            "tipo_cuenta",
            "telefono_pago_movil",
            "activo",
            "empresa",
            "cargo",
            "contacto",
        ]
        read_only_fields = ["dias_vacaciones_disponibles"]

    def validate_numero_cuenta(self, value: str) -> str:
        limpio = str(value or "").strip()
        if not limpio:
            return ""
        digitos = "".join(ch for ch in limpio if ch.isdigit())
        if len(digitos) < 10 or len(digitos) > 32 or digitos == "0" * len(digitos):
            raise serializers.ValidationError(
                "El número de cuenta bancaria debe contener entre 10 y 32 dígitos válidos."
            )
        return limpio

    def validate(self, attrs):
        fecha_ing = attrs.get("fecha_ingreso", getattr(self.instance, "fecha_ingreso", None))
        fecha_egr = attrs.get("fecha_egreso", getattr(self.instance, "fecha_egreso", None))
        if fecha_egr and fecha_ing and fecha_egr < fecha_ing:
            raise serializers.ValidationError(
                {"fecha_egreso": "La fecha de egreso no puede ser anterior a la fecha de ingreso."}
            )
        return attrs


class BeneficioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Beneficio
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_beneficio",
            "nombre_beneficio",
            "descripcion",
            "tipo_beneficio",
            "monto_fijo",
            "porcentaje_salario",
            "es_obligatorio",
            "activo",
            "fecha_creacion",
            "id_empresa",
        ]


class BeneficioEmpleadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = BeneficioEmpleado
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_beneficio_empleado",
            "fecha_inicio",
            "fecha_fin",
            "monto_personalizado",
            "porcentaje_personalizado",
            "estado",
            "observaciones",
            "fecha_creacion",
            "id_empleado",
            "id_beneficio",
        ]


class TipoLicenciaSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoLicencia
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_tipo_licencia",
            "nombre_tipo",
            "descripcion",
            "es_remunerada",
            "dias_maximos_por_año",
            "requiere_aprobacion",
            "activo",
            "fecha_creacion",
            "id_empresa",
        ]


class LicenciaEmpleadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = LicenciaEmpleado
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_licencia",
            "fecha_inicio",
            "fecha_fin",
            "dias_solicitados",
            "motivo",
            "estado",
            "fecha_aprobacion",
            "observaciones_aprobacion",
            "fecha_creacion",
            "id_empleado",
            "id_tipo_licencia",
            "id_aprobador",
        ]
