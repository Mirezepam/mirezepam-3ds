"""Codificador de imagen de Mirezepam: decide que trozos de pantalla viajan y como.

La 3DS guarda sus pantallas rotadas: cada fila de la imagen rotada (240 px) es una
columna de la pantalla. Por eso trabajamos sobre la imagen ya rotada:

  * "banda"  = 16 filas de la imagen rotada (16 columnas de pantalla).
  * "recorte"= dentro de una banda, solo el tramo [x0, x1) que cambio (multiplo de 16).

Optimizaciones (ninguna empeora la imagen final):

  1. Recortes: si cambia el cursor o una letra, viaja un cuadrito y no la franja entera
     de 240 px. Menos datos por Wi-Fi y la 3DS decodifica menos.
  2. Huffman optimizado: tablas a medida de cada JPEG (mismos pixeles, ~5-10% menos).
  3. Refinado: lo que se mando con calidad ligera (porque la 3DS iba saturada) queda
     "pendiente" y se reenvia con la calidad objetivo en cuanto hay hueco. La imagen
     quieta siempre termina con la calidad objetivo exacta.
"""
import io

from PIL import Image, ImageChops

ALTO_BANDA = 16
ANCHO = 240                 # ancho de la imagen rotada (= alto de la pantalla)
GRANO = 16                  # los recortes se alinean a 16 px (MCU de JPEG 4:2:0)


def _jpeg(img, calidad, submuestreo):
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=calidad, subsampling=submuestreo, optimize=True)
    return buf.getvalue()


class Codificador:
    """Una pantalla. codificar() devuelve [(fila, filas, x0, ancho, jpeg)]."""

    def __init__(self, recortes=True, rotar=True, ancho=ANCHO):
        self.recortes = recortes        # False: siempre bandas de ancho completo (3DS antigua)
        self.rotar = rotar              # 3DS: imagen rotada; DS (Mirezepam Lite): tal cual, filas de 256
        self.ancho = ancho
        self.prev = None                # ultima imagen rotada enviada (Image)
        self.prev_bytes = None
        self.pendiente = {}             # banda -> (x0, x1) mandado por debajo de la calidad objetivo
        self._ult_img = None            # la misma imagen otra vez = nada cambio (atajo)

    def reiniciar(self):
        self.prev = None
        self.prev_bytes = None
        self._ult_img = None
        self.pendiente.clear()

    # ------------------------------------------------------------ cambios ----
    def _cambios(self, rot, crudo):
        """{banda: (x0, x1)} de lo que cambio respecto a lo ultimo enviado."""
        n = rot.height // ALTO_BANDA
        if self.prev is None or self.prev.size != rot.size:
            return {k: (0, self.ancho) for k in range(n)}
        tb = ALTO_BANDA * self.ancho * 3
        viejo = self.prev_bytes
        cambios = {}
        dif = None
        for k in range(n):
            if crudo[k * tb:(k + 1) * tb] == viejo[k * tb:(k + 1) * tb]:
                continue
            if not self.recortes:
                cambios[k] = (0, self.ancho)
                continue
            if dif is None:
                dif = ImageChops.difference(rot, self.prev)
            caja = dif.crop((0, k * ALTO_BANDA, self.ancho, (k + 1) * ALTO_BANDA)).getbbox()
            if caja:
                cambios[k] = (caja[0], caja[2])
        return cambios

    def _alinear(self, x0, x1):
        if not self.recortes:
            return 0, self.ancho
        x0 = x0 // GRANO * GRANO
        x1 = min(self.ancho, -(-x1 // GRANO) * GRANO)
        return x0, x1

    def _tramos(self, zonas):
        """Junta bandas vecinas (huecos de 1) en un solo JPEG: cada JPEG lleva ~300 B de cabecera.
        zonas: {banda: (x0, x1)} -> [(a, b, x0, x1)]"""
        claves = sorted(zonas)
        tramos = []
        i = 0
        while i < len(claves):
            a = b = claves[i]
            x0, x1 = zonas[a]
            j = i + 1
            while j < len(claves) and claves[j] - b <= 2:
                nx0, nx1 = zonas[claves[j]]
                # no unir si el recorte comun seria mucho mas grande que los dos por separado
                union = (min(x0, nx0), max(x1, nx1))
                area_union = (claves[j] - a + 1) * (union[1] - union[0])
                area_sep = (b - a + 1) * (x1 - x0) + (nx1 - nx0)
                if area_union > area_sep * 1.6 + 2 * self.ancho:
                    break
                b = claves[j]
                x0, x1 = union
                j += 1
            tramos.append((a, b + 1, x0, x1))
            i = j
        return tramos

    def _codificar_tramos(self, rot, zonas, calidad, submuestreo):
        salida = []
        for a, b, x0, x1 in self._tramos(zonas):
            x0, x1 = self._alinear(x0, x1)
            caja = (x0, a * ALTO_BANDA, x1, b * ALTO_BANDA)
            sub = rot if caja == (0, 0) + rot.size else rot.crop(caja)
            salida.append((a * ALTO_BANDA, (b - a) * ALTO_BANDA, x0, x1 - x0, _jpeg(sub, calidad, submuestreo)))
        return salida

    # -------------------------------------------------------------- uso ----
    def codificar(self, img, calidad, submuestreo, objetivo, sub_objetivo, refinar=False, presupuesto=0):
        """img: imagen de pantalla sin rotar. calidad/submuestreo: para lo que cambio ahora.
        objetivo/sub_objetivo: calidad final. refinar: aprovechar para reenviar pendientes
        (hasta 'presupuesto' bytes). Devuelve [(fila, filas, x0, ancho, jpeg)]."""
        if img is self._ult_img and self.prev is not None:
            rot, cambios = self.prev, {}            # el host no recompuso nada: ni rotar ni comparar
        else:
            rot = img.transpose(Image.Transpose.ROTATE_270) if self.rotar else img
            crudo = rot.tobytes()
            cambios = {} if crudo == self.prev_bytes else self._cambios(rot, crudo)
            self.prev, self.prev_bytes = rot, crudo
            self._ult_img = img

        ligero = (calidad, submuestreo) != (objetivo, sub_objetivo)
        salida = self._codificar_tramos(rot, cambios, calidad, submuestreo) if cambios else []
        for k, (x0, x1) in cambios.items():
            x0, x1 = self._alinear(x0, x1)
            if ligero:
                p = self.pendiente.get(k)
                self.pendiente[k] = (min(x0, p[0]), max(x1, p[1])) if p else (x0, x1)
            else:
                p = self.pendiente.get(k)
                if p and x0 <= p[0] and x1 >= p[1]:
                    del self.pendiente[k]          # tapado entero con la calidad buena

        if refinar and self.pendiente:
            gastado = sum(len(j) for *_, j in salida)
            listos = {k: v for k, v in self.pendiente.items() if k not in cambios}
            for tramo in self._codificar_tramos(rot, listos, objetivo, sub_objetivo):
                if salida and gastado + len(tramo[4]) > presupuesto:
                    break
                salida.append(tramo)
                gastado += len(tramo[4])
                fila, filas = tramo[0], tramo[1]
                for k in range(fila // ALTO_BANDA, (fila + filas) // ALTO_BANDA):
                    p = self.pendiente.get(k)
                    if p and tramo[2] <= p[0] and tramo[2] + tramo[3] >= p[1]:
                        del self.pendiente[k]
        return salida
