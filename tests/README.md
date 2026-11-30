# Tests del optimizador

```
pip install -r requirements.txt
python3 -m pytest tests -q
```

| Archivo | Qué prueba |
|---|---|
| `test_oraculo.py` | El conteo del script da lo mismo que el Resumen de la hoja (cambios, sobra y falta). |
| `test_reglas.py` | Reglas del retuneo y de las piezas, con casos reales del historial y lo que mostró la vista previa. También la recomendación de biblioteca. |
| `test_propiedades.py` | Lo que todo resultado tiene que cumplir: 8 piezas y 40 líneas, sin que falte Crit, Precision ni godstats, nunca peor que hoy, la prioridad entre perfiles. |
| `test_fuerza_bruta.py` | En inventarios chicos al azar, el solver encuentra el mismo mínimo que probar todas las combinaciones. |
| `test_bordes.py` | Datos mal cargados: errores claros, nunca una respuesta inventada. |
| `test_regresiones.py` | Errores que ya pasaron una vez y no tienen que volver. |

## Probar con tu propia hoja

Exportá la hoja como `.xlsx` y ponela en `tests/fixtures/reales/`. El test de oráculo la toma sola y compara el conteo del script con el Resumen de tu hoja.

Para que el optimizador sepa qué ya salió en cada línea R, agregá a Inventario una columna **«Excluidas en R»** con lo que ya salió, separado por comas. Si no lo sabés, poné «?»: los retuneos de esa pieza salen marcados para confirmar en la vista previa.

`fixtures/hoja_rev181.xlsx` es una foto de ejemplo que arma `make_fixture.py`.
