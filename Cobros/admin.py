from django.contrib import admin, messages

from .models import Cliente, Vehiculo, Espacio, Tarifa, Ingreso, Cobro


class VehiculoInline(admin.TabularInline):
    model = Vehiculo
    extra = 0
    autocomplete_fields = ['cliente']


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('identificacion', 'nombre', 'apellido', 'telefono', 'correo')
    search_fields = ('identificacion', 'nombre', 'apellido', 'telefono', 'correo')
    inlines = [VehiculoInline]


class IngresoInline(admin.TabularInline):
    model = Ingreso
    extra = 0
    autocomplete_fields = ['vehiculo', 'espacio', 'tarifa']
    fields = ('vehiculo', 'espacio', 'tarifa', 'estado', 'fecha_entrada', 'fecha_salida')
    readonly_fields = ('fecha_entrada',)


@admin.register(Vehiculo)
class VehiculoAdmin(admin.ModelAdmin):
    list_display = ('placa', 'cliente', 'marca', 'modelo', 'color')
    search_fields = ('placa', 'marca', 'modelo', 'color', 'cliente__nombre', 'cliente__apellido')
    list_filter = ('marca', 'color')
    autocomplete_fields = ['cliente']
    inlines = [IngresoInline]


@admin.register(Espacio)
class EspacioAdmin(admin.ModelAdmin):
    list_display = ('numero', 'estado')
    list_filter = ('estado',)
    search_fields = ('numero',)


@admin.register(Tarifa)
class TarifaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'valor_por_hora')
    search_fields = ('nombre',)


@admin.register(Ingreso)
class IngresoAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'vehiculo', 'espacio', 'tarifa', 'estado',
        'fecha_entrada', 'fecha_salida', 'duracion_horas', 'total_estimado'
    )
    search_fields = (
        'vehiculo__placa', 'vehiculo__cliente__nombre',
        'vehiculo__cliente__apellido', 'espacio__numero'
    )
    list_filter = ('estado', 'espacio', 'tarifa')
    autocomplete_fields = ['vehiculo', 'espacio', 'tarifa']
    readonly_fields = ('fecha_entrada', 'duracion_horas', 'total_estimado')
    fields = ('vehiculo', 'espacio', 'tarifa', 'estado', 'fecha_entrada', 'fecha_salida', 'duracion_horas', 'total_estimado')

    def duracion_horas(self, obj):
        return obj.duracion_horas()
    duracion_horas.short_description = 'Duración (horas)'

    def total_estimado(self, obj):
        total = obj.calcular_total()
        return f"${total}" if total is not None else '-'
    total_estimado.short_description = 'Total estimado'


@admin.register(Cobro)
class CobroAdmin(admin.ModelAdmin):
    list_display = ('id', 'ingreso', 'total', 'estado', 'metodo_pago', 'fecha_pago')
    search_fields = ('ingreso__vehiculo__placa', 'ingreso__espacio__numero')
    list_filter = ('estado', 'metodo_pago', 'fecha_pago')
    autocomplete_fields = ['ingreso']
    readonly_fields = ('fecha_pago',)
    change_form_template = 'admin/Cobros/cobro/change_form.html'

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['show_calculate_total'] = True
        return super().changeform_view(request, object_id, form_url, extra_context)

    def save_model(self, request, obj, form, change):
        if '_calculate_total' in request.POST and obj.ingreso:
            total = obj.calcular_total()
            if total is not None:
                obj.total = total
                messages.success(request, f'Pago calculado: ${total}')
            else:
                messages.warning(request, 'No se puede calcular el pago: ingrese una tarifa y una fecha de salida en el ingreso.')
        super().save_model(request, obj, form, change)
