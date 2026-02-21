import base64

from app.pipeline.nodes.image_generator import get_storage_service
from app.pipeline.state import BookPipelineState


def generate_pdf_bytes(kid_name: str, moral: str, pages: list[dict], image_data: list[bytes]) -> bytes:
    """Generate a PDF from story pages and images using WeasyPrint."""
    from weasyprint import HTML

    html_parts = [f"""
    <html><head><style>
        @page {{ size: A4; margin: 0; }}
        body {{ font-family: 'Georgia', serif; margin: 0; padding: 0; }}
        .cover {{ display: flex; flex-direction: column; align-items: center;
                  justify-content: center; height: 100vh; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                  color: white; text-align: center; }}
        .cover h1 {{ font-size: 48px; margin-bottom: 10px; }}
        .cover h2 {{ font-size: 24px; font-weight: normal; opacity: 0.9; }}
        .page {{ page-break-before: always; display: flex; flex-direction: column;
                 align-items: center; padding: 40px; height: calc(100vh - 80px); }}
        .page img {{ max-width: 100%; max-height: 60vh; border-radius: 12px;
                     box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
        .page p {{ font-size: 22px; line-height: 1.6; text-align: center;
                   margin-top: 30px; max-width: 600px; }}
    </style></head><body>
    <div class="cover">
        <h1>{kid_name}'s Adventure</h1>
        <h2>A story about {moral}</h2>
    </div>
    """]

    for i, page in enumerate(pages):
        img_b64 = base64.b64encode(image_data[i]).decode() if i < len(image_data) else ""
        html_parts.append(f"""
        <div class="page">
            <img src="data:image/png;base64,{img_b64}" alt="Page {page['page_number']}" />
            <p>{page['text']}</p>
        </div>
        """)

    html_parts.append("</body></html>")
    html_string = "".join(html_parts)

    return HTML(string=html_string).write_pdf()


async def pdf_composer_node(state: BookPipelineState) -> dict:
    storage = get_storage_service()

    image_data = []
    for url in state["image_urls"]:
        data = await storage.download_file(url)
        image_data.append(data)

    pdf_bytes = generate_pdf_bytes(
        kid_name=state["kid_name"],
        moral=state["moral"],
        pages=state["story_pages"],
        image_data=image_data,
    )

    pdf_url = await storage.upload_file(
        file_content=pdf_bytes,
        filename="book.pdf",
        content_type="application/pdf",
        folder="books/pdfs",
    )

    return {
        "pdf_url": pdf_url,
        "current_step": "done",
    }
