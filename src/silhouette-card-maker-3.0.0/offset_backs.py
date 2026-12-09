"""Apply an SCM recto/verso offset to an existing PDF, touching only the back pages.

Same geometry as SCM's offset_pdf.py (x, y in pixels at 300 ppi, angle in degrees, back pages
= even pages; utilities.offset_images does the shift and rotation), with two differences:
- front pages are copied as they are (no re-rendering at all);
- each back page is processed at the resolution of its own embedded image (e.g. 1200 ppi for
  a PDF exported at 1200), not at a fixed ppi, then saved as JPEG quality 100, 4:4:4.
Pages that are not a single full-page image (not made by SCM) are rendered at --ppi instead.

Usage: python offset_backs.py in.pdf out.pdf -x 0 -y 6 -a 0.31 [--ppi 600]
"""
import argparse
import io
import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
from PIL import Image

from utilities import offset_images


def full_page_image(page):
    """The page's only object if it is an image covering the whole page, else None."""
    objs = list(page.get_objects(max_depth=1))
    if len(objs) != 1 or objs[0].type != pdfium_c.FPDF_PAGEOBJ_IMAGE:
        return None
    obj = objs[0]
    w, h = page.get_size()
    l, b, r, t = obj.get_bounds()
    if abs(l) > 1 or abs(b) > 1 or abs(r - w) > 1 or abs(t - h) > 1:
        return None
    return obj


def offset_backs(src, dst, x, y, angle, fallback_ppi=600):
    pdf = pdfium.PdfDocument(src)
    report = []
    for i in range(1, len(pdf), 2):  # back pages: 2, 4, 6...
        page = pdf[i]
        w_pt, h_pt = page.get_size()
        obj = full_page_image(page)
        if obj is not None:
            img = obj.get_bitmap(render=False).to_pil().convert('RGB')
            matrix = obj.get_matrix()
            ppi = round(img.width / (w_pt / 72))
        else:
            ppi = fallback_ppi
            img = page.render(scale=ppi / 72).to_pil().convert('RGB')
            matrix = pdfium.PdfMatrix().scale(w_pt, h_pt)
        # exactly SCM's transform (back page = 2nd image of the pair)
        new = offset_images([img, img], x, y, ppi, angle)[1]

        buf = io.BytesIO()
        new.save(buf, format='JPEG', quality=100, subsampling=0)
        buf.seek(0)
        for o in list(page.get_objects(max_depth=1)):
            page.remove_obj(o)
        image = pdfium.PdfImage.new(pdf)
        image.load_jpeg(buf, inline=False)
        image.set_matrix(matrix)
        page.insert_obj(image)
        page.gen_content()
        report.append((i + 1, ppi, 'image' if obj is not None else 'rendered'))
    pdf.save(dst)
    return report


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('pdf_path')
    ap.add_argument('output_pdf_path')
    ap.add_argument('-x', '--x_offset', type=int, default=0)
    ap.add_argument('-y', '--y_offset', type=int, default=0)
    ap.add_argument('-a', '--angle', type=float, default=0.0)
    ap.add_argument('--ppi', type=int, default=600, help='Only for back pages that are not a single full-page image.')
    a = ap.parse_args()
    for page_no, ppi, how in offset_backs(a.pdf_path, a.output_pdf_path, a.x_offset, a.y_offset, a.angle, a.ppi):
        print(f'Page {page_no}: offset applied at {ppi} ppi ({how})')
    print(f'Offset PDF: {a.output_pdf_path} (front pages untouched)')
