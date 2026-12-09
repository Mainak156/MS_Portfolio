import os
import socket


try:
    import spaces
except ImportError:
    class _SpacesFallback:
        @staticmethod
        def GPU(duration: int = 0):
            def decorator(func):
                return func

            return decorator

    spaces = _SpacesFallback()


import gradio as gr
import uvicorn

from app.main import app as fastapi_app


@spaces.GPU(duration=15)
def run_gpu_status_check() -> str:
    return "ZeroGPU status: ready"


with gr.Blocks(title="Mainak Sen — AI & Systems Storefront") as demo:
    gr.Markdown(
        "# Mainak Sen — AI & Systems Storefront\n\n"
        "**Storefront status:** Running\n\n"
        "[Open the storefront](/)"
    )
    gpu_status = gr.Markdown("ZeroGPU status: idle")
    gpu_check_button = gr.Button("Check ZeroGPU status")
    gpu_check_button.click(
        fn=run_gpu_status_check,
        outputs=gpu_status,
    )


app = gr.mount_gradio_app(fastapi_app, demo, path="/gradio")


def _port_is_available(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(("0.0.0.0", port))
        except OSError:
            return False
    return True


def run() -> None:
    port = int(os.getenv("PORT", "7860"))
    if not _port_is_available(port):
        print(
            f"Skipping uvicorn bind: port {port} is already in use "
            "by the managed Space runner."
        )
        return

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )


if __name__ == "__main__":
    run()
