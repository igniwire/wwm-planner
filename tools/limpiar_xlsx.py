"""Limpia los metadatos personales de un .xlsx y busca datos sensibles en su contenido.

Uso: python3 -I limpiar_xlsx.py entrada.xlsx salida.xlsx [palabra_a_buscar ...]

- Reemplaza autor, último editor, empresa y responsable por ALIAS.
- Quita propiedades personalizadas, personas de comentarios y miniaturas.
- Avisa si alguna palabra buscada aparece en cualquier parte del archivo.
"""
import re
import sys
import zipfile

ALIAS = "intelliwire"
QUITAR = {"docProps/custom.xml", "docProps/thumbnail.jpeg", "docProps/thumbnail.png"}
QUITAR_PREFIJOS = ("xl/persons/",)


def limpiar_core(xml):
    for tag in ("dc:creator", "cp:lastModifiedBy"):
        xml = re.sub(rf"<{tag}(\s[^>]*)?>.*?</{tag}>", rf"<{tag}\1>{ALIAS}</{tag}>", xml, flags=re.S)
    for tag in ("dc:title", "dc:subject", "dc:description", "cp:keywords", "cp:category"):
        xml = re.sub(rf"<{tag}(\s[^>]*)?>.*?</{tag}>", rf"<{tag}\1></{tag}>", xml, flags=re.S)
    return xml


def limpiar_app(xml):
    for tag in ("Company", "Manager"):
        xml = re.sub(rf"<{tag}(\s[^>]*)?>.*?</{tag}>", rf"<{tag}\1></{tag}>", xml, flags=re.S)
    return xml


def sin_referencias(xml):
    # Saca de [Content_Types].xml y de los .rels lo que se quitó.
    xml = re.sub(r'<Override[^>]*PartName="/(docProps/custom\.xml|docProps/thumbnail\.\w+|xl/persons/[^"]*)"[^>]*/>', "", xml)
    xml = re.sub(r'<Relationship[^>]*Target="[^"]*(custom\.xml|thumbnail\.\w+|persons/[^"]*)"[^>]*/>', "", xml)
    return xml


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    entrada, salida, buscar = sys.argv[1], sys.argv[2], [p.lower() for p in sys.argv[3:]]
    hallazgos = []
    with zipfile.ZipFile(entrada) as zin, zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            nombre = item.filename
            if nombre in QUITAR or nombre.startswith(QUITAR_PREFIJOS):
                print(f"quitado: {nombre}")
                continue
            datos = zin.read(nombre)
            if nombre.endswith((".xml", ".rels")):
                texto = datos.decode("utf-8")
                if nombre == "docProps/core.xml":
                    texto = limpiar_core(texto)
                elif nombre == "docProps/app.xml":
                    texto = limpiar_app(texto)
                elif nombre == "[Content_Types].xml" or nombre.endswith(".rels"):
                    texto = sin_referencias(texto)
                for palabra in buscar:
                    if palabra in texto.lower():
                        hallazgos.append((palabra, nombre))
                datos = texto.encode("utf-8")
            zout.writestr(item, datos)
    print(f"listo: {salida}")
    if hallazgos:
        print("\nATENCIÓN: palabras encontradas después de limpiar:")
        for palabra, nombre in hallazgos:
            print(f"  '{palabra}' en {nombre}")
    elif buscar:
        print("No quedó ninguna de las palabras buscadas.")


if __name__ == "__main__":
    main()
