import asyncio
import selectors
import uvicorn


def create_selector_loop():
    return asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )


if __name__ == "__main__":
    config = uvicorn.Config(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        loop="asyncio",
    )

    server = uvicorn.Server(config)

    with asyncio.Runner(
        loop_factory=create_selector_loop
    ) as runner:
        runner.run(server.serve())
