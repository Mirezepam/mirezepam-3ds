"""Textos de la app del PC: ingles (por defecto), espanol y japones."""
import ctypes

IDIOMAS = ["auto", "en", "es", "ja"]
NOMBRE_IDIOMA = {"en": "English", "es": "Español", "ja": "日本語"}

T = {
    "subtitulo": ("Remote desktop server for your Nintendo 3DS.",
                  "Servidor de escritorio remoto para tu Nintendo 3DS.",
                  "ニンテンドー3DS用リモートデスクトップサーバー"),
    "servidor": ("SERVER", "SERVIDOR", "サーバー"),
    "encendido": ("On · port {p}", "Encendido · puerto {p}", "オン・ポート {p}"),
    "apagado": ("Off", "Apagado", "オフ"),
    "lote": ("Lot v0.8", "Lote v0.8", "ロット v0.8"),
    "caducidad": ("Exp.: never", "Cad.: nunca", "期限：なし"),
    "clave_tit": ("KEY FOR THE 3DS", "CLAVE PARA LA 3DS", "3DS用キー"),
    "clave_nota": ("Type it once on each 3DS. Dashes don't matter.",
                   "Se escribe una sola vez en cada 3DS. Los guiones no importan.",
                   "各3DSで一度だけ入力。ハイフンは不要です"),
    "copiar": ("Copy", "Copiar", "コピー"),
    "copiado": ("Copied", "Copiada", "コピーしました"),
    "clave_nueva": ("New key", "Clave nueva", "新しいキー"),
    "clave_nueva_q": ("Make a new key? Every 3DS will have to type the new one.",
                      "¿Crear una clave nueva? Todas las 3DS tendrán que escribir la nueva.",
                      "新しいキーを作りますか？すべての3DSで入力し直す必要があります"),
    "en_uso": ("IN USE NOW", "EN USO AHORA", "使用状況"),
    "esperando": ("Waiting for the 3DS...", "Esperando a la 3DS...", "3DSを待っています…"),
    "apagado_largo": ("Server off", "Servidor apagado", "サーバーはオフです"),
    "conectada": ("{m} connected", "{m} conectada", "{m} 接続中"),
    "desde": ("From {o} · {modo}", "Desde {o} · {modo}", "{o} から・{modo}"),
    "modo_raton": ("mouse mode", "modo ratón", "マウスモード"),
    "modo_mando": ("gamepad mode", "modo mando", "パッドモード"),
    "fps": ("fps", "fps", "fps"),
    "ms": ("ms", "ms", "ms"),
    "calidad": ("quality", "calidad", "画質"),
    "imagen": ("image", "imagen", "画像"),
    "desconectar": ("Disconnect 3DS", "Desconectar 3DS", "3DSを切断"),
    "donde_tit": ("WHERE THE 3DS FINDS YOU", "DÓNDE TE ENCUENTRA LA 3DS", "3DSからの接続先"),
    "en_casa": ("At home", "En casa", "自宅"),
    "automatico": ("automatic", "automático", "自動"),
    "desde_internet": ("From the internet", "Desde internet", "インターネット"),
    "upnp_abierto": ("router open · {ip}", "router abierto · {ip}", "ルーター開放・{ip}"),
    "upnp_off": ("off", "desactivado", "オフ"),
    "upnp_probando": ("opening router...", "abriendo el router...", "ルーターを設定中…"),
    "upnp_no": ("router said no", "el router no deja", "ルーターが拒否"),
    "upnp_cgnat": ("ISP blocks it (CGNAT)", "tu proveedor lo bloquea (CGNAT)", "プロバイダーが遮断（CGNAT）"),
    "int_off": ("Off", "No", "オフ"),
    "int_router": ("Router", "Router", "ルーター"),
    "int_tunel": ("Tunnel", "Túnel", "トンネル"),
    "int_relay": ("Relay", "Relay", "中継"),
    "en_3ds": ("On the 3DS: {d}", "En la 3DS: {d}", "3DSで入力: {d}"),
    "tunel_conectando": ("connecting the tunnel...", "conectando el túnel...", "トンネル接続中…"),
    "tunel_error": ("tunnel server not answering", "el servidor del túnel no responde", "トンネルサーバー応答なし"),
    "tunel_activo": ("tunnel ready", "túnel listo", "トンネル準備完了"),
    "relay_listo": ("relay: room {s}", "relay: sala {s}", "中継：ルーム {s}"),
    "relay_falta": ("type the relay server", "escribe el servidor relay", "中継サーバーを入力"),
    "tunel_srv": ("Tunnel server (bore)", "Servidor del túnel (bore)", "トンネルサーバー（bore）"),
    "internet_nota": ("Router: if your ISP allows it. Tunnel: no ports, via a bore server. Relay: your own free server, always works.",
                      "Router: si tu proveedor lo deja. Túnel: sin puertos, vía un servidor bore. Relay: tu propio servidor gratis, funciona siempre.",
                      "ルーター：可能な場合。トンネル：bore経由。中継：自分のサーバーで確実"),
    "relay_tit": ("Relay server (optional)", "Servidor relay (opcional)", "中継サーバー（任意）"),
    "relay_nota": ("If your ISP won't open ports, use a relay. Room: {s}",
                   "Si tu proveedor no deja abrir puertos, usa un relay. Sala: {s}",
                   "ポートを開けない場合は中継を使用。ルーム：{s}"),
    "activar_internet": ("Enable internet access", "Activar acceso por internet", "インターネット接続を有効化"),
    "posologia": ("DIRECTIONS (SETTINGS)", "POSOLOGÍA (AJUSTES)", "用法（設定）"),
    "iniciar_windows": ("Start with Windows", "Iniciar con Windows", "Windows起動時に開始"),
    "bandeja_cerrar": ("On close, stay in the tray", "Al cerrar, quedarse en la bandeja", "閉じてもトレイに常駐"),
    "calidad_auto": ("Automatic quality", "Calidad automática", "自動画質"),
    "config_avanzada": ("Advanced settings...", "Configuración avanzada...", "詳細設定…"),
    "pie": ("Keep away from lag. Read the leaflet (README) before use.",
            "Mantener fuera del alcance del lag. Leer el prospecto antes de usar.",
            "ラグの届かない所に保管。使用前に説明書をお読みください"),
    # configuracion
    "configuracion": ("Settings", "Configuración", "設定"),
    "general": ("General", "General", "一般"),
    "imagen_tab": ("Image", "Imagen", "画質"),
    "controles": ("Controls", "Controles", "操作"),
    "red": ("Network", "Red e internet", "ネットワーク"),
    "seguridad": ("Security", "Seguridad", "セキュリティ"),
    "acerca": ("About", "Acerca de", "情報"),
    "mapeo": ("Mapping", "Mapeo", "割り当て"),
    "atajos": ("Shortcuts", "Atajos", "ショートカット"),
    "mapeo_tit": ("BUTTON MAPPING · GAMEPAD MODE", "MAPEO DE BOTONES · MODO MANDO", "ボタン割り当て・パッドモード"),
    "mapeo_nota": ("L / R on automatic (LT · ↓LB) = triggers LT / RT, and hold ↓ + L / R for LB / RB. "
                   "Give L or R a fixed button to turn that off. Circle Pad = left stick; C-Stick or the touch "
                   "screen in Stick mode = right stick.",
                   "L / R en automático (LT · ↓LB) = gatillos LT / RT, y mantén ↓ + L / R para LB / RB. "
                   "Si le das a L o R un botón fijo, eso se desactiva. Circle Pad = stick izquierdo; C-Stick o la "
                   "pantalla táctil en modo Stick = stick derecho.",
                   "L/Rが自動（LT · ↓LB）のとき：L/R＝LT/RT、↓を押しながらL/RでLB/RB。"
                   "L/Rに固定ボタンを割り当てるとこの動作は無効。スライドパッド＝左スティック、"
                   "Cスティックまたはタッチ（スティックモード）＝右スティック。"),
    "mapeo_reset": ("Reset mapping", "Restablecer mapeo", "割り当てを初期化"),
    "mapeo_ninguno": ("none", "nada", "なし"),
    "mapeo_toque": ("tap", "toque", "タップ"),
    "atajos_tit": ("MY SHORTCUTS · ON THE 3DS: MORE › ★ MINE", "MIS ATAJOS · EN LA 3DS: MÁS › ★ MÍOS",
                   "マイショートカット・3DS：その他 › ★マイ"),
    "atajos_nota": ("Turn on the keys you want to hold (Ctrl, Shift, Alt, Win) and pick the last key with − / + "
                    "or by clicking its name. The name is optional. They show up on the 3DS as soon as you save.",
                    "Enciende las teclas que se mantienen (Ctrl, Shift, Alt, Win) y elige la última tecla con − / + "
                    "o haciendo clic en su nombre. El nombre es opcional. Aparecen en la 3DS en cuanto guardas.",
                    "押したままにするキー（Ctrl・Shift・Alt・Win）をオンにし、最後のキーを−/+または名前をクリックして選択。"
                    "名前は省略可。保存するとすぐ3DSに表示されます。"),
    "atajo_nombre": ("Name", "Nombre", "名前"),
    "atajo_teclas": ("Keys", "Teclas", "キー"),
    "atajos_reset": ("Default shortcuts", "Atajos de fábrica", "初期ショートカット"),
    "idioma_tit": ("LANGUAGE · IDIOMA · 言語", "IDIOMA · LANGUAGE · 言語", "言語 · LANGUAGE · IDIOMA"),
    "automatico_idioma": ("Automatic", "Automático", "自動"),
    "idioma_nota": ("Automatic uses the Windows language: now {i}. Other languages: English.",
                    "Automático usa el idioma de Windows: ahora {i}. Otros idiomas: inglés.",
                    "自動：Windowsの言語（現在 {i}）。その他は英語"),
    "al_arrancar": ("ON START", "AL ARRANCAR", "起動時"),
    "empezar_bandeja": ("Start minimized in the tray", "Empezar minimizada en la bandeja", "トレイで最小化して開始"),
    "servidor_al_abrir": ("Turn on the server when opening", "Encender el servidor al abrir", "起動時にサーバーをオン"),
    "aviso": ("Notify when a 3DS connects", "Aviso cuando se conecta una 3DS", "3DS接続時に通知"),
    "buscar_act": ("Check for updates when it opens", "Buscar actualizaciones al abrir", "起動時に更新を確認"),
    "buscar_ahora": ("Check for updates", "Buscar actualizaciones", "更新を確認"),
    "act_tit": ("Update available", "Hay una actualización", "アップデートがあります"),
    "act_texto": ("Mirezepam v{n} is out (you have v{a}). Update now? The app closes for a moment and reopens "
                  "by itself; your key and settings are kept.",
                  "Ya salió Mirezepam v{n} (tienes la v{a}). ¿Actualizar ahora? La app se cierra un momento y se "
                  "vuelve a abrir sola; tu clave y tus ajustes se conservan.",
                  "Mirezepam v{n} が公開されました（現在 v{a}）。今すぐ更新しますか？アプリは一度閉じて自動で再起動します。"
                  "キーと設定はそのままです。"),
    "act_si": ("Update", "Actualizar", "更新する"),
    "act_luego": ("Later", "Más tarde", "あとで"),
    "act_omitir": ("Skip this one", "Omitir esta", "スキップ"),
    "act_bajando": ("Downloading… {p}%", "Descargando… {p}%", "ダウンロード中… {p}%"),
    "act_error": ("The update couldn't be downloaded. Try again later or get it from GitHub.",
                  "No se pudo descargar la actualización. Prueba más tarde o bájala de GitHub.",
                  "ダウンロードできませんでした。後でもう一度試すか、GitHubから入手してください。"),
    "act_github": ("Open GitHub", "Abrir GitHub", "GitHubを開く"),
    "act_al_dia": ("You have the latest version (v{v}).", "Tienes la última versión (v{v}).", "最新バージョンです（v{v}）。"),
    "act_sin_red": ("Couldn't check for updates. Is there internet?", "No se pudo comprobar. ¿Hay internet?",
                    "更新を確認できませんでした。インターネット接続を確認してください。"),
    "imagen_detalle": ("IMAGE (DETAIL)", "IMAGEN (DETALLE)", "画質（詳細）"),
    "calidad_max": ("Max quality", "Calidad máxima", "最大画質"),
    "fps_max": ("Max FPS", "FPS máximos", "最大FPS"),
    "realzar": ("Sharpen text (HD)", "Realzar texto (HD)", "文字をくっきり（HD）"),
    "cursor": ("Show the mouse pointer", "Mostrar el cursor", "マウスカーソルを表示"),
    "monitor": ("Monitor", "Monitor", "モニター"),
    "imagen_nota": ("The 3DS can ask for less, never for more than this.",
                    "La 3DS puede pedir menos, nunca más que esto.",
                    "3DSはこれ以下のみ要求できます"),
    "mando_virtual": ("Virtual Xbox gamepad (ViGEm)", "Mando virtual de Xbox (ViGEm)", "仮想Xboxコントローラー（ViGEm）"),
    "vigem_ok": ("ViGEmBus installed and working", "ViGEmBus instalado y funcionando", "ViGEmBusは正常です"),
    "vigem_no": ("ViGEmBus not found: mouse and keyboard still work",
                 "ViGEmBus no está: el ratón y el teclado siguen funcionando",
                 "ViGEmBusなし：マウスとキーボードは使えます"),
    "puerto": ("Port", "Puerto", "ポート"),
    "upnp": ("Open the port on the router (UPnP)", "Abrir el puerto en el router (UPnP)", "ルーターのポートを開く（UPnP）"),
    "upnp_nota": ("Lets the 3DS connect from any network with your public IP. Everything stays encrypted with the key.",
                  "Deja que la 3DS se conecte desde cualquier red con tu IP pública. Todo sigue cifrado con la clave.",
                  "公開IPでどこからでも接続できます。通信はキーで暗号化されます"),
    "sala": ("Room", "Sala", "ルーム"),
    "seguridad_nota": ("Only a 3DS with the key can connect. Images and controls travel encrypted (ChaCha20-Poly1305).",
                       "Solo una 3DS con la clave puede conectarse. Imagen y controles viajan cifrados (ChaCha20-Poly1305).",
                       "キーを持つ3DSのみ接続可能。映像と操作は暗号化されます（ChaCha20-Poly1305）"),
    "acerca_nota": ("Mirezepam v0.8 · fonts Pixelify Sans and DotGothic16 (SIL Open Font License).",
                    "Mirezepam v0.8 · fuentes Pixelify Sans y DotGothic16 (licencia SIL Open Font).",
                    "Mirezepam v0.8・フォント Pixelify Sans / DotGothic16（SIL OFL）"),
    "valores_fabrica": ("Factory settings", "Valores de fábrica", "初期設定に戻す"),
    "guardar": ("Save", "Guardar", "保存"),
    "abrir": ("Open Mirezepam", "Abrir Mirezepam", "Mirezepamを開く"),
    "salir": ("Quit", "Salir", "終了"),
    "notif_conectada": ("{m} connected", "{m} conectada", "{m} が接続しました"),
    "notif_clave": ("Wrong key from {o}", "Clave incorrecta desde {o}", "{o} からのキーが違います"),
    "ya_abierta": ("Mirezepam is already open (look in the tray).", "Mirezepam ya está abierta (mira en la bandeja).",
                   "Mirezepamは既に起動しています（トレイを確認）"),
    "puerto_cambiado": ("Port in use: Mirezepam is now on port {p}.", "Puerto ocupado: Mirezepam usa ahora el puerto {p}.",
                        "ポート使用中：ポート {p} を使用します"),
    "puerto_ocupado": ("Port {p} is in use by another program.", "El puerto {p} lo usa otro programa.",
                       "ポート {p} は他のプログラムが使用中です"),
}


def idioma_windows():
    """'es' o 'ja' si Windows esta en esos idiomas; si no, 'en'."""
    try:
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return {0x0A: "es", 0x11: "ja"}.get(lid, "en")
    except Exception:
        return "en"


class Textos:
    def __init__(self, idioma="auto"):
        self.fijar(idioma)

    def fijar(self, idioma):
        self.codigo = idioma_windows() if idioma == "auto" else idioma
        if self.codigo not in ("en", "es", "ja"):
            self.codigo = "en"
        self.i = ("en", "es", "ja").index(self.codigo)

    def __call__(self, clave, **kw):
        return T[clave][self.i].format(**kw)
