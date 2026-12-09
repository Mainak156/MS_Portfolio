import os
import socket
import time


os.environ.setdefault(
    "OPENAI_API_KEY",
    os.getenv("NVIDIA_API_KEY") or "hf-space-placeholder-key",
)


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
demo.app = app


try:
    from spaces import zero

    zero.startup()
except Exception as exc:
    print(f"ZeroGPU startup registration unavailable: {exc}")


if __name__ == "__main__":
    port = int(os.getenv("PORT", "7860"))
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.25)
        port_is_in_use = sock.connect_ex(("127.0.0.1", port)) == 0

    if port_is_in_use:
        print(
            f"Skipping application launch: port {port} is already active "
            "in the Hugging Face Space runner."
        )
        try:
            while True:
                time.sleep(3600)
        except (KeyboardInterrupt, SystemExit):
            pass
    else:
        try:
            demo.launch(
                server_name="0.0.0.0",
                server_port=port,
                ssr_mode=False,
            )
        except OSError as exc:
            print(
                f"Skipping application launch: port {port} could not be bound: "
                f"{exc}"
            )
