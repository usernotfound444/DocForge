"""Round-trip real OOXML inputs through a separate Windows LibreOffice install."""
from pathlib import Path
from tempfile import TemporaryDirectory
from docx import Document
from pptx import Presentation
from xlsxwriter import Workbook
from pypdf import PdfReader
from office import office
from zipfile import ZipFile

with TemporaryDirectory() as folder:
    root = Path(folder)
    marker = "Northwind"
    word = Document()
    word.add_paragraph(marker)
    word.save(root/'sample.docx')
    with Workbook(str(root/'sample.xlsx')) as book:
        book.add_worksheet().write(0,0,marker)
    slides = Presentation()
    slides.slides.add_slide(slides.slide_layouts[0]).shapes.title.text = marker
    slides.save(root/'sample.pptx')
    for file in sorted(root.glob('sample.*')):
        output = file.with_suffix(file.suffix+'.pdf')
        office(file,output)
        pdf = PdfReader(output)
        assert len(pdf.pages)==1 and marker in pdf.pages[0].extract_text(),file
        print(file.suffix,'passed')
        with ZipFile(file,'a') as archive:
            archive.writestr('embeddings/example.bin',b'test')
        try:
            office(file,output)
        except ValueError as error:
            assert 'rejected' in str(error)
        else:
            raise AssertionError('Embedded file accepted')
