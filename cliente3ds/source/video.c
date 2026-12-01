// Decodifica JPEG directo al framebuffer.
// El host ya manda la imagen rotada 90 grados (240 de ancho x 400/320 de alto),
// que es exactamente como la 3DS guarda sus pantallas en memoria: cada fila del
// JPEG es una columna de la pantalla. Asi no hay que rotar ni copiar nada.
#include <3ds.h>
#include <setjmp.h>
#include <stdio.h>
#include <string.h>

#include <jpeglib.h>

#include "cursor.h"
#include "ui.h"
#include "video.h"

typedef struct {
	struct jpeg_error_mgr pub;
	jmp_buf salto;
} ErrorJpeg;

static void error_salir(j_common_ptr cinfo)
{
	ErrorJpeg *e = (ErrorJpeg *)cinfo->err;
	longjmp(e->salto, 1);
}

static void sin_mensajes(j_common_ptr cinfo) { (void)cinfo; }

static struct jpeg_decompress_struct dec;
static ErrorJpeg err;
static bool listo;

void video_iniciar(void)
{
	if (listo) return;
	dec.err = jpeg_std_error(&err.pub);
	err.pub.error_exit = error_salir;
	err.pub.output_message = sin_mensajes;
	jpeg_create_decompress(&dec);
	listo = true;
}

void video_fin(void)
{
	if (listo) jpeg_destroy_decompress(&dec);
	listo = false;
}

void video_modo_stream(bool ancho800)
{
	// gfxSet3D y gfxSetWide comparten el "modo" de la pantalla de arriba:
	// el 3D se apaga ANTES de pedir los 800 px, si no lo deshace.
	gfxSet3D(false);
	gfxSetScreenFormat(GFX_TOP, GSP_BGR8_OES);
	gfxSetScreenFormat(GFX_BOTTOM, GSP_BGR8_OES);
	ui_doble(GFX_TOP, false);            // el video se decodifica directo en la pantalla visible
	gfxSetWide(ancho800);
	cursor_reiniciar(ancho800);          // la pantalla se limpia: el cursor se repinta luego
	u16 w, h;
	u8 *fb = gfxGetFramebuffer(GFX_TOP, GFX_LEFT, &w, &h);
	memset(fb, 0, w * h * 3);
	gfxFlushBuffers();
	gfxScreenSwapBuffers(GFX_TOP, false);
}

void video_abajo_directo(void)
{
	ui_doble(GFX_BOTTOM, false);
	u16 w, h;
	u8 *fb = gfxGetFramebuffer(GFX_BOTTOM, GFX_LEFT, &w, &h);
	memset(fb, 0, w * h * 3);
	gfxFlushBuffers();
	gfxScreenSwapBuffers(GFX_BOTTOM, false);
}

int video_decodificar(gfxScreen_t pantalla, int fila, int filas, const u8 *jpg, size_t n)
{
	u16 w, h;
	u8 *fb = gfxGetFramebuffer(pantalla, GFX_LEFT, &w, &h);   // w = 240, h = 400 o 320
	return video_decodificar_en(fb, h, fila, filas, 0, 240, jpg, n);
}

// x0/ancho: recorte dentro de la fila rotada (= tramo vertical de la pantalla)
int video_decodificar_en(u8 *fb, int h, int fila, int filas, int x0, int ancho, const u8 *jpg, size_t n)
{
	const int w = 240;
	if (fila < 0 || fila + filas > h || x0 < 0 || ancho <= 0 || x0 + ancho > w) return -3;
	fb += ((size_t)fila * w + x0) * 3;
	if (setjmp(err.salto)) {
		jpeg_abort_decompress(&dec);
		return -1;
	}
	jpeg_mem_src(&dec, (unsigned char *)jpg, n);
	jpeg_read_header(&dec, TRUE);
	dec.out_color_space = JCS_EXT_BGR;
	dec.dct_method = JDCT_IFAST;
	dec.do_fancy_upsampling = FALSE;
	dec.do_block_smoothing = FALSE;
	jpeg_start_decompress(&dec);
	if ((int)dec.output_width != ancho || (int)dec.output_height != filas) {
		jpeg_abort_decompress(&dec);
		return -2;
	}
	while (dec.output_scanline < dec.output_height) {
		JSAMPROW ptr[8];
		int k;
		for (k = 0; k < 8; k++)
			ptr[k] = fb + (size_t)(dec.output_scanline + k) * w * 3;
		int quedan = dec.output_height - dec.output_scanline;
		jpeg_read_scanlines(&dec, ptr, quedan < 8 ? quedan : 8);
	}
	jpeg_finish_decompress(&dec);
	return 0;
}

void video_presentar(bool abajo)
{
	gfxFlushBuffers();
	gfxScreenSwapBuffers(GFX_TOP, false);
	if (abajo) gfxScreenSwapBuffers(GFX_BOTTOM, false);
}
