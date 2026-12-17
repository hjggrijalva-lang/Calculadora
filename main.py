import re
from kivymd.app import MDApp
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle, Rectangle, Line
from kivy.core.window import Window
from kivy.animation import Animation
from kivy.utils import platform
from kivymd.uix.label import MDLabel, MDIcon
from kivymd.uix.button import MDIconButton

# Tamaño tipo teléfono solo para pruebas en computadora (se ignora en Android)
if platform != "android":
    Window.size = (375, 780)


class BotonCircular(Button):
    """Botón circular con borde sutil, sombra interna y animación de presión."""

    def __init__(self, bg_color=(0.11, 0.11, 0.12, 1), text_color=(1, 1, 1, 1), icon_name=None, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.base_color = bg_color
        self.color = text_color
        self.font_size = "25sp"
        self.bold = True
        self.icono = None
        self.escala_actual = 1.0

        with self.canvas.before:
            self.color_inst = Color(*self.base_color)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size)
            # Borde muy sutil para dar profundidad estilo cristal oscuro
            self.borde_color = Color(1, 1, 1, 0.06)
            self.borde = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, 30), width=1.1)

        if icon_name:
            self.icono = MDIcon(
                icon=icon_name,
                theme_text_color="Custom",
                text_color=text_color,
                font_size="24sp",
                halign="center",
                valign="middle",
            )
            self.add_widget(self.icono)

        self.bind(pos=self.actualizar_forma, size=self.actualizar_forma, state=self.al_tocar)

    def actualizar_forma(self, *args):
        lado = min(self.width, self.height) * self.escala_actual
        pos_x = self.center_x - lado / 2
        pos_y = self.center_y - lado / 2
        radio = lado / 2

        self.rect.size = (lado, lado)
        self.rect.pos = (pos_x, pos_y)
        self.rect.radius = [radio]

        self.borde.rounded_rectangle = (pos_x, pos_y, lado, lado, radio)

        if self.icono:
            self.icono.size = self.size
            self.icono.pos = self.pos

    def al_tocar(self, instance, value):
        if value == "down":
            self.color_inst.rgba = [min(c + 0.16, 1) for c in self.base_color[:3]] + [1]
            self.escala_actual = 0.93
        else:
            self.color_inst.rgba = self.base_color
            self.escala_actual = 1.0
        self.actualizar_forma()


class ItemHistorial(Button):
    """Tarjeta individual dentro del historial que permite reutilizar el resultado."""

    def __init__(self, expresion, resultado, al_seleccionar, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.size_hint_y = None
        self.height = 74
        self.resultado = resultado
        self.al_seleccionar = al_seleccionar

        with self.canvas.before:
            self.bg_color = Color(0.13, 0.13, 0.14, 1)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[16])

        contenedor = BoxLayout(orientation="vertical", padding=[14, 8, 14, 8], spacing=2)
        self.lbl_expr = MDLabel(
            text=expresion,
            halign="right",
            theme_text_color="Custom",
            text_color=(0.6, 0.6, 0.63, 1),
            font_size="15sp",
        )
        self.lbl_res = MDLabel(
            text=f"= {resultado}",
            halign="right",
            theme_text_color="Custom",
            text_color=(0.98, 0.45, 0.12, 1),
            font_size="21sp",
            bold=True,
        )
        contenedor.add_widget(self.lbl_expr)
        contenedor.add_widget(self.lbl_res)
        self.add_widget(contenedor)

        self.bind(pos=self._sync, size=self._sync, state=self._touch_fx)
        contenedor.bind(pos=self._sync_inner, size=self._sync_inner)
        self.contenedor = contenedor

    def _sync(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.contenedor.pos = self.pos
        self.contenedor.size = self.size

    def _sync_inner(self, *args):
        pass

    def _touch_fx(self, instance, value):
        self.bg_color.rgba = (0.20, 0.20, 0.22, 1) if value == "down" else (0.13, 0.13, 0.14, 1)

    def on_release(self):
        self.al_seleccionar(self.resultado)


class Calculadora(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.historial_abierto = False

        # Fondo negro profundo (#050505)
        with self.canvas.before:
            Color(0.02, 0.02, 0.02, 1)
            self.bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self.actualizar_bg, size=self.actualizar_bg)

        self.raiz = FloatLayout()
        layout_principal = BoxLayout(orientation="vertical", padding=[18, 12, 18, 22], spacing=12)

        # 1. BARRA SUPERIOR MINIMALISTA
        barra_superior = BoxLayout(size_hint=(1, 0.07))
        self.btn_historial = MDIconButton(
            icon="history",
            theme_text_color="Custom",
            text_color=(0.78, 0.78, 0.80, 1),
            icon_size="26sp",
            on_press=self.alternar_historial,
        )
        barra_superior.add_widget(self.btn_historial)
        barra_superior.add_widget(BoxLayout())
        layout_principal.add_widget(barra_superior)

        # 2. PANTALLA DE CÁLCULO (Con auto-ajuste de tamaño de letra)
        contenedor_pantalla = BoxLayout(
            orientation="vertical",
            size_hint=(1, 0.29),
            padding=[6, 0, 6, 8],
            spacing=6,
        )
        contenedor_pantalla.add_widget(BoxLayout(size_hint=(1, 0.25)))

        self.lbl_expresion = MDLabel(
            text="0",
            halign="right",
            valign="bottom",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            font_size="42sp",
            bold=True,
            size_hint=(1, 0.45),
        )
        self.lbl_preview = MDLabel(
            text="",
            halign="right",
            valign="top",
            theme_text_color="Custom",
            text_color=(0.55, 0.55, 0.58, 1),
            font_size="24sp",
            size_hint=(1, 0.30),
        )
        contenedor_pantalla.add_widget(self.lbl_expresion)
        contenedor_pantalla.add_widget(self.lbl_preview)
        layout_principal.add_widget(contenedor_pantalla)

        # Línea separadora sutil entre pantalla y teclado
        separador = BoxLayout(size_hint=(1, None), height=1)
        with separador.canvas:
            Color(1, 1, 1, 0.07)
            self.sep_rect = Rectangle(pos=separador.pos, size=separador.size)
        separador.bind(
            pos=lambda inst, val: setattr(self.sep_rect, "pos", val),
            size=lambda inst, val: setattr(self.sep_rect, "size", val),
        )
        layout_principal.add_widget(separador)

        # 3. TECLADO CIRCULAR CALIBRADO (4x5)
        grid = GridLayout(cols=4, spacing=14, size_hint=(1, 0.62), padding=[0, 6, 0, 0])

        gris_num = (0.11, 0.11, 0.12, 1)      # Dígitos oscuros elegantes
        gris_op = (0.20, 0.20, 0.22, 1)       # Operadores secundarios
        naranja = (0.96, 0.40, 0.06, 1)       # Acento principal (=)
        texto_acento = (0.98, 0.48, 0.14, 1)  # Texto naranja suave para 'C'

        botones = [
            ("C", gris_op, texto_acento, None),
            ("×", gris_op, (1, 1, 1, 1), None),
            ("÷", gris_op, (1, 1, 1, 1), None),
            ("BORRAR", gris_op, (1, 1, 1, 1), "backspace-outline"),

            ("7", gris_num, (1, 1, 1, 1), None),
            ("8", gris_num, (1, 1, 1, 1), None),
            ("9", gris_num, (1, 1, 1, 1), None),
            ("-", gris_op, (1, 1, 1, 1), None),

            ("4", gris_num, (1, 1, 1, 1), None),
            ("5", gris_num, (1, 1, 1, 1), None),
            ("6", gris_num, (1, 1, 1, 1), None),
            ("+", gris_op, (1, 1, 1, 1), None),

            ("1", gris_num, (1, 1, 1, 1), None),
            ("2", gris_num, (1, 1, 1, 1), None),
            ("3", gris_num, (1, 1, 1, 1), None),
            ("%", gris_op, (1, 1, 1, 1), None),

            ("+/-", gris_num, (1, 1, 1, 1), None),
            ("0", gris_num, (1, 1, 1, 1), None),
            (",", gris_num, (1, 1, 1, 1), None),
            ("=", naranja, (1, 1, 1, 1), None),
        ]

        for texto, bg_col, txt_col, icono in botones:
            if texto == "BORRAR":
                btn = BotonCircular(text="", bg_color=bg_col, text_color=txt_col, icon_name=icono)
                btn.bind(on_press=self.borrar_ultimo)
            else:
                btn = BotonCircular(text=texto, bg_color=bg_col, text_color=txt_col)
                btn.bind(on_press=self.al_presionar)
            grid.add_widget(btn)

        layout_principal.add_widget(grid)
        self.raiz.add_widget(layout_principal)

        # 4. PANEL DESLIZABLE DE HISTORIAL CON ANIMACIÓN SUAVE
        self.panel_historial = BoxLayout(
            orientation="vertical",
            size_hint=(1, 0.64),
            pos_hint={"x": 0, "y": -0.70},
            padding=[18, 12, 18, 20],
            spacing=10,
        )
        with self.panel_historial.canvas.before:
            Color(0.08, 0.08, 0.09, 0.99)
            self.hist_bg = RoundedRectangle(
                pos=self.panel_historial.pos,
                size=self.panel_historial.size,
                radius=[28, 28, 0, 0],
            )
            Color(1, 1, 1, 0.08)
            self.hist_borde = Line(
                rounded_rectangle=(
                    self.panel_historial.x,
                    self.panel_historial.y,
                    self.panel_historial.width,
                    self.panel_historial.height,
                    28,
                ),
                width=1,
            )
        self.panel_historial.bind(pos=self.actualizar_hist_bg, size=self.actualizar_hist_bg)

        # Píldora superior decorativa (estilo bottom sheet moderno)
        pildora_box = BoxLayout(size_hint=(1, None), height=10)
        pildora_box.add_widget(BoxLayout())
        pildora = BoxLayout(size_hint=(None, None), size=(42, 4))
        with pildora.canvas:
            Color(1, 1, 1, 0.25)
            self.pil_rect = RoundedRectangle(pos=pildora.pos, size=pildora.size, radius=[2])
        pildora.bind(
            pos=lambda i, v: setattr(self.pil_rect, "pos", v),
            size=lambda i, v: setattr(self.pil_rect, "size", v),
        )
        pildora_box.add_widget(pildora)
        pildora_box.add_widget(BoxLayout())
        self.panel_historial.add_widget(pildora_box)

        # Cabecera del historial
        cabecera_hist = BoxLayout(size_hint=(1, None), height=44)
        cabecera_hist.add_widget(
            MDLabel(
                text="Historial",
                theme_text_color="Custom",
                text_color=(1, 1, 1, 1),
                font_style="H6",
                bold=True,
            )
        )
        btn_limpiar_hist = MDIconButton(
            icon="trash-can-outline",
            theme_text_color="Custom",
            text_color=(0.96, 0.40, 0.06, 1),
            on_press=self.borrar_historial,
        )
        cabecera_hist.add_widget(btn_limpiar_hist)
        self.panel_historial.add_widget(cabecera_hist)

        # Lista desplazable de tarjetas
        scroll = ScrollView(size_hint=(1, 1))
        self.contenedor_items_hist = BoxLayout(
            orientation="vertical",
            spacing=10,
            size_hint_y=None,
            padding=[0, 4, 0, 10],
        )
        self.contenedor_items_hist.bind(minimum_height=self.contenedor_items_hist.setter("height"))

        self.lbl_vacio = MDLabel(
            text="Aún no hay operaciones guardadas",
            halign="center",
            theme_text_color="Custom",
            text_color=(0.45, 0.45, 0.48, 1),
            font_size="16sp",
            size_hint_y=None,
            height=120,
        )
        self.contenedor_items_hist.add_widget(self.lbl_vacio)

        scroll.add_widget(self.contenedor_items_hist)
        self.panel_historial.add_widget(scroll)

        self.raiz.add_widget(self.panel_historial)
        self.add_widget(self.raiz)

    def actualizar_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    def actualizar_hist_bg(self, *args):
        self.hist_bg.pos = self.panel_historial.pos
        self.hist_bg.size = self.panel_historial.size
        self.hist_borde.rounded_rectangle = (
            self.panel_historial.x,
            self.panel_historial.y,
            self.panel_historial.width,
            self.panel_historial.height,
            28,
        )

    def alternar_historial(self, *args):
        self.historial_abierto = not self.historial_abierto
        destino_y = 0 if self.historial_abierto else -0.70
        self.btn_historial.text_color = (
            (0.96, 0.40, 0.06, 1) if self.historial_abierto else (0.78, 0.78, 0.80, 1)
        )
        anim = Animation(pos_hint={"x": 0, "y": destino_y}, duration=0.25, t="out_cubic")
        anim.start(self.panel_historial)

    def usar_desde_historial(self, valor):
        self.lbl_expresion.text = valor
        self.lbl_preview.text = ""
        self.ajustar_tamano_fuente()
        if self.historial_abierto:
            self.alternar_historial()

    def borrar_historial(self, *args):
        self.contenedor_items_hist.clear_widgets()
        self.contenedor_items_hist.add_widget(self.lbl_vacio)

    def ajustar_tamano_fuente(self):
        """Reduce gradualmente la fuente si la operación es muy larga."""
        largo = len(self.lbl_expresion.text)
        if largo <= 10:
            self.lbl_expresion.font_size = "42sp"
        elif largo <= 15:
            self.lbl_expresion.font_size = "32sp"
        elif largo <= 22:
            self.lbl_expresion.font_size = "25sp"
        else:
            self.lbl_expresion.font_size = "20sp"

    def borrar_ultimo(self, *args):
        actual = self.lbl_expresion.text
        if len(actual) > 1 and actual != "Error":
            self.lbl_expresion.text = actual[:-1]
        else:
            self.lbl_expresion.text = "0"
        self.ajustar_tamano_fuente()
        self.actualizar_preview()

    def preparar_expresion(self, expr):
        expr_py = expr.replace("×", "*").replace("÷", "/").replace(",", ".")
        expr_py = re.sub(r"(?<![0-9])\.", "0.", expr_py)
        return expr_py

    def formatear_numero(self, valor):
        if isinstance(valor, float):
            if valor.is_integer():
                return str(int(valor))
            return f"{round(valor, 8)}".replace(".", ",")
        return str(valor).replace(".", ",")

    def actualizar_preview(self):
        expr = self.lbl_expresion.text
        try:
            expr_py = self.preparar_expresion(expr)
            if any(op in expr_py[1:] for op in ["+", "-", "*", "/"]):
                res = eval(expr_py)
                self.lbl_preview.text = self.formatear_numero(res)
            else:
                self.lbl_preview.text = ""
        except Exception:
            self.lbl_preview.text = ""

    def al_presionar(self, instance):
        tecla = instance.text
        actual = self.lbl_expresion.text

        if tecla == "C":
            self.lbl_expresion.text = "0"
            self.lbl_preview.text = ""

        elif tecla == "%":
            try:
                val = eval(self.preparar_expresion(actual)) / 100
                self.lbl_expresion.text = self.formatear_numero(val)
                self.actualizar_preview()
            except Exception:
                pass

        elif tecla == "+/-":
            if actual not in ["0", "Error"]:
                if actual.startswith("-"):
                    self.lbl_expresion.text = actual[1:]
                else:
                    self.lbl_expresion.text = "-" + actual
                self.actualizar_preview()

        elif tecla == "=":
            try:
                resultado_num = eval(self.preparar_expresion(actual))
                resultado_str = self.formatear_numero(resultado_num)

                # Quitar mensaje vacío si es la primera operación
                if self.lbl_vacio in self.contenedor_items_hist.children:
                    self.contenedor_items_hist.remove_widget(self.lbl_vacio)

                # Agregar tarjeta interactiva al principio del historial
                tarjeta = ItemHistorial(
                    expresion=actual,
                    resultado=resultado_str,
                    al_seleccionar=self.usar_desde_historial,
                )
                self.contenedor_items_hist.add_widget(tarjeta, index=len(self.contenedor_items_hist.children))

                self.lbl_expresion.text = resultado_str
                self.lbl_preview.text = ""
            except Exception:
                self.lbl_expresion.text = "Error"
                self.lbl_preview.text = ""

        else:
            if actual in ["0", "Error"] and tecla not in ["+", "-", "×", "÷", ","]:
                self.lbl_expresion.text = tecla
            else:
                self.lbl_expresion.text += tecla
            self.actualizar_preview()

        self.ajustar_tamano_fuente()


class Miapp(MDApp):
    def build(self):
        SC = ScreenManager()
        SC.add_widget(Calculadora(name="calculadora"))
        self.theme_cls.theme_style = "Dark"
        return SC


Miapp().run()
