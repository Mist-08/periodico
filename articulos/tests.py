from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Articulo, Comentario


class PruebasArticulos(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora", email="autora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.otro = Usuario.objects.create_user(
            username="otro", email="otro@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.articulo = Articulo.objects.create(
            titulo="Un buen título", cuerpo="Texto del artículo.", autor=cls.autora
        )

    def test_modelo(self):
        self.assertEqual(str(self.articulo), "Un buen título")
        self.assertEqual(
            self.articulo.get_absolute_url(), f"/articulos/{self.articulo.pk}/"
        )

    def test_lista_publica(self):
        respuesta = self.client.get(reverse("articulo_lista"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "articulos/lista.html")
        self.assertContains(respuesta, "Un buen título")

    def test_detalle_publico(self):
        respuesta = self.client.get(self.articulo.get_absolute_url())
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Texto del artículo.")
        self.assertNotContains(respuesta, "Editar")

    def test_crear_requiere_sesion(self):
        respuesta = self.client.get(reverse("articulo_nuevo"))
        self.assertRedirects(
            respuesta, f"{reverse('login')}?next={reverse('articulo_nuevo')}"
        )

    def test_crear_asigna_autor(self):
        self.client.force_login(self.otro)
        respuesta = self.client.post(
            reverse("articulo_nuevo"), {"titulo": "Nuevo", "cuerpo": "Hola."}
        )
        nuevo = Articulo.objects.get(titulo="Nuevo")
        self.assertRedirects(respuesta, nuevo.get_absolute_url())
        self.assertEqual(nuevo.autor, self.otro)

    def test_autor_puede_editar(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(
            reverse("articulo_editar", args=[self.articulo.pk]),
            {"titulo": "Título corregido", "cuerpo": "Texto del artículo."},
        )
        self.assertRedirects(respuesta, self.articulo.get_absolute_url())
        self.articulo.refresh_from_db()
        self.assertEqual(self.articulo.titulo, "Título corregido")

    def test_otro_usuario_no_puede_editar(self):
        self.client.force_login(self.otro)
        respuesta = self.client.get(reverse("articulo_editar", args=[self.articulo.pk]))
        self.assertEqual(respuesta.status_code, 403)
        self.assertTemplateUsed(respuesta, "403.html")
        self.assertContains(respuesta, "Acceso denegado", status_code=403)

    def test_otro_usuario_no_puede_eliminar(self):
        self.client.force_login(self.otro)
        respuesta = self.client.post(
            reverse("articulo_eliminar", args=[self.articulo.pk])
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(Articulo.objects.filter(pk=self.articulo.pk).exists())

    def test_autor_puede_eliminar(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(
            reverse("articulo_eliminar", args=[self.articulo.pk])
        )
        self.assertRedirects(respuesta, reverse("articulo_lista"))
        self.assertFalse(Articulo.objects.filter(pk=self.articulo.pk).exists())

    # Retos 2.18

    def test_staff_puede_editar(self):
        editora = get_user_model().objects.create_user(
            username="editora", password="Clave-segura-2026", is_staff=True
        )
        self.client.force_login(editora)
        respuesta = self.client.post(
            reverse("articulo_editar", args=[self.articulo.pk]),
            {"titulo": "Corregido por la editora", "cuerpo": "Texto del artículo."},
        )
        self.assertRedirects(respuesta, self.articulo.get_absolute_url())
        self.articulo.refresh_from_db()
        self.assertEqual(self.articulo.titulo, "Corregido por la editora")
        self.assertEqual(self.articulo.autor, self.autora)

    def test_inicio_tiene_boton_leer_articulos(self):
        respuesta = self.client.get(reverse("inicio"))
        self.assertContains(respuesta, "Leer los artículos")
        self.assertContains(respuesta, reverse("articulo_lista"))


class PruebasMisArticulos(TestCase):
    """Reto 2.18: la página "Mis artículos" en /articulos/mios/."""

    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora", password="Clave-segura-2026"
        )
        cls.otro = Usuario.objects.create_user(
            username="otro", password="Clave-segura-2026"
        )
        Articulo.objects.create(titulo="Mío", cuerpo="Texto.", autor=cls.autora)
        Articulo.objects.create(titulo="Ajeno", cuerpo="Texto.", autor=cls.otro)

    def test_url(self):
        self.assertEqual(reverse("articulo_mios"), "/articulos/mios/")

    def test_requiere_sesion(self):
        respuesta = self.client.get(reverse("articulo_mios"))
        self.assertRedirects(
            respuesta, f"{reverse('login')}?next={reverse('articulo_mios')}"
        )

    def test_solo_muestra_los_del_usuario(self):
        self.client.force_login(self.autora)
        respuesta = self.client.get(reverse("articulo_mios"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "articulos/mios.html")
        self.assertContains(respuesta, "Mío")
        self.assertNotContains(respuesta, "Ajeno")
        self.assertEqual(
            list(respuesta.context["articulo_list"].values_list("titulo", flat=True)),
            ["Mío"],
        )

    def test_sin_articulos(self):
        nueva = get_user_model().objects.create_user(
            username="nueva", password="Clave-segura-2026"
        )
        self.client.force_login(nueva)
        respuesta = self.client.get(reverse("articulo_mios"))
        self.assertContains(respuesta, "Todavía no has escrito artículos.")


class PruebasComentarios(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora", email="autora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.lector = Usuario.objects.create_user(
            username="lector", email="lector@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.articulo = Articulo.objects.create(
            titulo="Un buen título", cuerpo="Texto del artículo.", autor=cls.autora
        )
        cls.comentario = Comentario.objects.create(
            articulo=cls.articulo, comentario="Muy interesante.", autor=cls.lector
        )
        cls.url_comentar = reverse("articulo_comentar", args=[cls.articulo.pk])

    def test_modelo(self):
        self.assertEqual(str(self.comentario), "Muy interesante.")
        self.assertEqual(self.articulo.comentarios.count(), 1)

    def test_detalle_muestra_comentarios(self):
        respuesta = self.client.get(self.articulo.get_absolute_url())
        self.assertContains(respuesta, "Comentarios (1)")
        self.assertContains(respuesta, "Muy interesante.")
        self.assertContains(respuesta, "Inicia sesión")

    def test_comentar_requiere_sesion(self):
        respuesta = self.client.post(self.url_comentar, {"comentario": "Hola."})
        self.assertRedirects(respuesta, f"{reverse('login')}?next={self.url_comentar}")
        self.assertEqual(Comentario.objects.count(), 1)

    def test_comentar(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(self.url_comentar, {"comentario": "¡Gracias!"})
        # Reto 2.19: después de comentar, la página baja a la sección de comentarios.
        self.assertRedirects(
            respuesta, f"{self.articulo.get_absolute_url()}#comentarios"
        )
        nuevo = Comentario.objects.get(comentario="¡Gracias!")
        self.assertEqual(nuevo.autor, self.autora)
        self.assertEqual(nuevo.articulo, self.articulo)

    def test_comentario_vacio(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(self.url_comentar, {"comentario": ""})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Este campo es obligatorio")
        self.assertEqual(Comentario.objects.count(), 1)

    def test_comentar_solo_por_post(self):
        self.client.force_login(self.autora)
        respuesta = self.client.get(self.url_comentar)
        self.assertEqual(respuesta.status_code, 405)

    # Retos 2.19

    def test_lista_muestra_numero_de_comentarios(self):
        Comentario.objects.create(
            articulo=self.articulo, comentario="Otro más.", autor=self.autora
        )
        respuesta = self.client.get(reverse("articulo_lista"))
        self.assertContains(respuesta, "2 comentarios")

    def test_lista_numero_de_comentarios_en_singular(self):
        respuesta = self.client.get(reverse("articulo_lista"))
        self.assertContains(respuesta, "1 comentario<")

    def test_etiqueta_autor(self):
        respuesta = self.client.get(self.articulo.get_absolute_url())
        self.assertNotContains(respuesta, "badge")
        Comentario.objects.create(
            articulo=self.articulo, comentario="Respuesta.", autor=self.autora
        )
        respuesta = self.client.get(self.articulo.get_absolute_url())
        self.assertContains(
            respuesta, '<span class="badge text-bg-primary">Autor</span>', count=1
        )

    def test_boton_eliminar_solo_para_el_autor_del_comentario(self):
        url = reverse("comentario_eliminar", args=[self.comentario.pk])
        self.client.force_login(self.autora)
        self.assertNotContains(self.client.get(self.articulo.get_absolute_url()), url)
        self.client.force_login(self.lector)
        self.assertContains(self.client.get(self.articulo.get_absolute_url()), url)

    def test_autor_elimina_su_comentario(self):
        self.client.force_login(self.lector)
        respuesta = self.client.post(
            reverse("comentario_eliminar", args=[self.comentario.pk])
        )
        self.assertRedirects(
            respuesta, f"{self.articulo.get_absolute_url()}#comentarios"
        )
        self.assertFalse(Comentario.objects.filter(pk=self.comentario.pk).exists())

    def test_otro_usuario_no_puede_eliminar_comentario(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(
            reverse("comentario_eliminar", args=[self.comentario.pk])
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(Comentario.objects.filter(pk=self.comentario.pk).exists())

    def test_eliminar_comentario_requiere_sesion(self):
        url = reverse("comentario_eliminar", args=[self.comentario.pk])
        respuesta = self.client.post(url)
        self.assertRedirects(respuesta, f"{reverse('login')}?next={url}")
        self.assertTrue(Comentario.objects.filter(pk=self.comentario.pk).exists())
