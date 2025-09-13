marca_totales = {}
precios_iniciales = {}

for order in records:
    for line in order.order_line:
        product = line.product_id
        product_id = product.id
        cantidad = line.product_uom_qty or 1.0

        if not line.x_precio:
            precio_asignado = product.lst_price  # Precio de ficha por defecto

            if order.pricelist_id:
                try:
                    # Obtener precio desde la lista de precios correctamente
                    precio_con_lista = order.pricelist_id._get_product_price(
                        product, cantidad, order.partner_id
                    )
                    if precio_con_lista and precio_con_lista > 0:
                        precio_asignado = precio_con_lista
                except:
                    pass  # Si falla, se queda con el lst_price

            precios_iniciales[product_id] = precio_asignado
            line.write({'x_precio': precio_asignado})

        price_final = precios_iniciales.get(product_id, line.price_unit)

        # Acumular montos por marca
        if product.product_tmpl_id.x_marca:
            marca = product.product_tmpl_id.x_marca.id
            if marca not in marca_totales:
                marca_totales[marca] = 0
            marca_totales[marca] += line.price_subtotal

# Aplicar descuentos en cascada SIN afectar `x_precio`
for order in records:
    for line in order.order_line:
        product = line.product_id
        product_id = product.id

        price_final = line.x_precio

        marca = product.product_tmpl_id.x_marca
        descuento_corte = 0

        if marca and marca.id in marca_totales:
            if marca_totales[marca.id] >= marca.x_corte:
                descuento_corte = marca.x_dcto_corte
            else:
                descuento_corte = 0

            if line.x_dcto_volumen == 0:
                line.write({'x_dcto_monto': descuento_corte})
            else:
                line.write({'x_dcto_monto': 0})

        if line.x_dcto_vencido > 0:
            price_final -= (price_final * (line.x_dcto_vencido / 100))
            line.write({
                'price_unit': price_final,
                'x_dcto_marca': 0,
                'x_dcto_cliente': 0,
                'x_dcto_monto': 0,
                'x_dcto_volumen': 0
            })
        else:
            price_final -= (price_final * (line.x_dcto_marca / 100))
            price_final -= (price_final * (line.x_dcto_cliente / 100))

            if line.x_dcto_volumen == 0:
                price_final -= (price_final * (line.x_dcto_monto / 100))

            price_final -= (price_final * (line.x_dcto_volumen / 100))
            price_final = round(price_final, 4)

        line.write({'price_unit': price_final})
