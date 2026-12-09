import os

import gradio as gr
import uvicorn

from app.main import app as fastapi_app


with gr.Blocks(title="Mainak Sen — AI & Systems Storefront") as demo:
    gr.Markdown(
        "# Mainak Sen — AI & Systems Storefront\n\n"
        "**Storefront status:** Running\n\n"
        "[Open the storefront](/)"
    )


app = gr.mount_gradio_app(fastapi_app, demo, path="/gradio")


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "7860")),
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
