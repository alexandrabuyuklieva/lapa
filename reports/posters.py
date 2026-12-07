from functools import cache
from io import BytesIO
from xml.sax.saxutils import escape

from django.conf import settings
from django.utils import timezone
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Frame, Paragraph

from .models import PetReport

PRIMARY = colors.HexColor("#e4572e")
FOUND = colors.HexColor("#0b7285")
REUNITED = colors.HexColor("#2b8a3e")
INK = colors.HexColor("#22223b")
MUTED = colors.HexColor("#6c757d")
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 15 * mm


@cache
def poster_fonts() -> tuple[str, str]:
    font_dir = settings.POSTER_FONT_DIR
    try:
        pdfmetrics.registerFont(TTFont("LapaSans", str(font_dir / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("LapaSans-Bold", str(font_dir / "DejaVuSans-Bold.ttf")))
    except OSError:
        return "Helvetica", "Helvetica-Bold"
    return "LapaSans", "LapaSans-Bold"


def report_public_url(report: PetReport) -> str:
    return f"{settings.SITE_URL}{report.get_absolute_url()}"


def qr_drawing(url: str, size: float) -> Drawing:
    widget = QrCodeWidget(url, barLevel="M")
    x1, y1, x2, y2 = widget.getBounds()
    drawing = Drawing(size, size, transform=[size / (x2 - x1), 0, 0, size / (y2 - y1), 0, 0])
    drawing.add(widget)
    return drawing


def photo_reader(report: PetReport) -> ImageReader | None:
    photo = report.primary_photo
    if not photo:
        return None
    try:
        with photo.image.open("rb") as handle:
            return ImageReader(BytesIO(handle.read()))
    except (OSError, ValueError):
        return None


def draw_fitted_image(pdf: canvas.Canvas, image: ImageReader, x: float, y: float, w: float, h: float) -> None:
    img_w, img_h = image.getSize()
    scale = min(w / img_w, h / img_h)
    draw_w, draw_h = img_w * scale, img_h * scale
    pdf.drawImage(
        image, x + (w - draw_w) / 2, y + (h - draw_h) / 2, draw_w, draw_h,
        preserveAspectRatio=True, mask="auto",
    )


def build_poster(report: PetReport) -> bytes:
    regular, bold = poster_fonts()
    accent = PRIMARY if report.kind == PetReport.Kind.LOST else FOUND
    if report.status == PetReport.Status.REUNITED:
        accent = REUNITED
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle(f"{report.get_kind_display()} – {report.title}")
    pdf.setAuthor("Lapa")

    header_height = 42 * mm
    pdf.setFillColor(accent)
    pdf.rect(0, PAGE_HEIGHT - header_height, PAGE_WIDTH, header_height, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    headline = "LOST" if report.kind == PetReport.Kind.LOST else "FOUND"
    headline = f"{headline} {report.species.name.upper()}"
    if report.status == PetReport.Status.REUNITED:
        headline = "HOME AGAIN ❤"
    size = 64
    while size > 28 and pdfmetrics.stringWidth(headline, bold, size) > PAGE_WIDTH - 2 * MARGIN:
        size -= 4
    pdf.setFont(bold, size)
    pdf.drawCentredString(PAGE_WIDTH / 2, PAGE_HEIGHT - 27 * mm, headline)
    pdf.setFont(regular, 13)
    pdf.drawCentredString(
        PAGE_WIDTH / 2, PAGE_HEIGHT - 36 * mm,
        f"{report.city} · last seen {timezone.localtime(report.last_seen_at):%d.%m.%Y %H:%M}",
    )

    photo_top = PAGE_HEIGHT - header_height - 8 * mm
    photo_height = 95 * mm
    photo_box = (MARGIN, photo_top - photo_height, PAGE_WIDTH - 2 * MARGIN, photo_height)
    image = photo_reader(report)
    if image:
        draw_fitted_image(pdf, image, *photo_box)
    else:
        pdf.setFillColor(colors.HexColor("#f4ece4"))
        pdf.roundRect(*photo_box, radius=6 * mm, stroke=0, fill=1)
        pdf.setFillColor(MUTED)
        pdf.setFont(regular, 16)
        pdf.drawCentredString(PAGE_WIDTH / 2, photo_top - photo_height / 2, "No photo yet")

    y = photo_top - photo_height - 14 * mm
    pdf.setFillColor(INK)
    pdf.setFont(bold, 30)
    pdf.drawString(MARGIN, y, report.title[:40])
    y -= 8 * mm
    pdf.setFont(regular, 13)
    pdf.setFillColor(MUTED)
    traits = [report.breed, report.color, report.get_sex_display(), report.get_size_display()]
    pdf.drawString(MARGIN, y, " · ".join(t for t in traits if t))

    qr_size = 45 * mm
    text_width = PAGE_WIDTH - 2 * MARGIN - qr_size - 8 * mm
    body_style = ParagraphStyle("body", fontName=regular, fontSize=12, leading=16, textColor=INK)
    label_style = ParagraphStyle("label", parent=body_style, fontName=bold)
    story = [Paragraph(escape(report.description).replace("\n", "<br/>"), body_style)]
    features = ", ".join(f.name for f in report.features.all())
    if features or report.features_details:
        details = "; ".join(part for part in (features, report.features_details) if part)
        story.append(Paragraph(f"<font name='{bold}'>Distinctive:</font> {escape(details)}", body_style))
    if report.address_hint:
        story.append(Paragraph(f"<font name='{bold}'>Where:</font> {escape(report.address_hint)}, {escape(str(report.city))}", body_style))
    phone = report.contact_phone or report.owner.profile.display_phone
    if phone:
        story.append(Paragraph(f"Call: {escape(phone)}", ParagraphStyle("phone", parent=label_style, fontSize=20, leading=28, spaceBefore=6, textColor=accent)))
    frame_top = y - 4 * mm
    frame_bottom = MARGIN + 14 * mm
    Frame(MARGIN, frame_bottom, text_width, frame_top - frame_bottom, leftPadding=0, rightPadding=0, showBoundary=0).addFromList(story, pdf)

    url = report_public_url(report)
    qr_x = PAGE_WIDTH - MARGIN - qr_size
    qr_y = frame_top - qr_size
    renderPDF.draw(qr_drawing(url, qr_size), pdf, qr_x, qr_y)
    pdf.setFont(regular, 9)
    pdf.setFillColor(MUTED)
    pdf.drawCentredString(qr_x + qr_size / 2, qr_y - 4 * mm, "Scan to see the map")
    pdf.drawCentredString(qr_x + qr_size / 2, qr_y - 8 * mm, "and report a sighting")

    pdf.setStrokeColor(accent)
    pdf.setLineWidth(1)
    pdf.line(MARGIN, MARGIN + 9 * mm, PAGE_WIDTH - MARGIN, MARGIN + 9 * mm)
    pdf.setFont(regular, 10)
    pdf.setFillColor(INK)
    pdf.drawString(MARGIN, MARGIN + 3 * mm, f"Lapa · Lost & found pets · report #{report.pk}")
    pdf.drawRightString(PAGE_WIDTH - MARGIN, MARGIN + 3 * mm, url)

    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
