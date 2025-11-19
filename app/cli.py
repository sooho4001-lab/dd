"""Command line interface for ByteDance Seedream/Seedance generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich import print as rich_print
from rich.console import Console
from rich.table import Table

from .client import ByteDanceClient
from .config import CONFIG_PATH, ServiceConfig, reset_config

app = typer.Typer(help="Generate images and videos with ByteDance Seedream/Seedance models.")
console = Console()


def _load_config() -> ServiceConfig:
    return ServiceConfig.load()


@app.command()
def show_config() -> None:
    """Display the currently stored configuration (excluding secrets)."""

    config = _load_config()
    data = config.as_dict().copy()
    if data.get("api_key"):
        data["api_key"] = "***configured***"

    table = Table(title="Current configuration")
    table.add_column("Field")
    table.add_column("Value")
    for key, value in data.items():
        if key == "api_key" and value == "":
            value = "<not set>"
        elif not value:
            value = "<not set>"
        table.add_row(key, str(value))

    console.print(table)
    console.print(f"Configuration file: {CONFIG_PATH}")


@app.command()
def configure(
    api_key: Optional[str] = typer.Option(None, prompt=False, help="ByteDance API key"),
    seedream_endpoint: Optional[str] = typer.Option(None, help="Endpoint for ByteDance-Seedream-4.0"),
    seedance_pro_endpoint: Optional[str] = typer.Option(None, help="Endpoint for ByteDance-Seedance-1.0-pro"),
    seedance_fast_endpoint: Optional[str] = typer.Option(None, help="Endpoint for ByteDance-Seedance-1.0-pro-fast"),
    seedance_lite_i2v_endpoint: Optional[str] = typer.Option(None, help="Endpoint for ByteDance-Seedance-1.0-lite-i2v"),
) -> None:
    """Interactively configure API credentials and endpoints."""

    config = _load_config()

    if api_key is None:
        api_key = typer.prompt("ByteDance API key", default=config.api_key or None, hide_input=True)
    if seedream_endpoint is None:
        seedream_endpoint = typer.prompt(
            "Seedream 4.0 endpoint", default=config.seedream_endpoint or None
        )
    if seedance_pro_endpoint is None:
        seedance_pro_endpoint = typer.prompt(
            "Seedance 1.0 Pro endpoint", default=config.seedance_pro_endpoint or None
        )
    if seedance_fast_endpoint is None:
        seedance_fast_endpoint = typer.prompt(
            "Seedance 1.0 Pro Fast endpoint", default=config.seedance_fast_endpoint or None
        )
    if seedance_lite_i2v_endpoint is None:
        seedance_lite_i2v_endpoint = typer.prompt(
            "Seedance 1.0 Lite I2V endpoint", default=config.seedance_lite_i2v_endpoint or None
        )

    config.api_key = api_key or ""
    config.seedream_endpoint = seedream_endpoint or ""
    config.seedance_pro_endpoint = seedance_pro_endpoint or ""
    config.seedance_fast_endpoint = seedance_fast_endpoint or ""
    config.seedance_lite_i2v_endpoint = seedance_lite_i2v_endpoint or ""
    config.save()

    console.print("[green]Configuration saved.[/green]")


@app.command()
def reset() -> None:
    """Remove the stored configuration."""

    if CONFIG_PATH.exists():
        reset_config()
        console.print(f"[yellow]Removed configuration at {CONFIG_PATH}[/yellow]")
    else:
        console.print("[yellow]No configuration file found.[/yellow]")


@app.command()
def generate_image(
    prompt: str = typer.Argument(..., help="Text prompt for the image."),
    negative_prompt: Optional[str] = typer.Option(None, help="Optional negative prompt."),
    aspect_ratio: Optional[str] = typer.Option(None, help="Aspect ratio (e.g. 1:1, 3:4, 16:9)."),
    cfg_scale: Optional[float] = typer.Option(None, help="Classifier-free guidance scale."),
    steps: Optional[int] = typer.Option(None, help="Number of diffusion steps."),
    seed: Optional[int] = typer.Option(None, help="Random seed for reproducibility."),
    extras: Optional[str] = typer.Option(
        None,
        help="Additional JSON payload merged into the request (for advanced parameters).",
    ),
    output_dir: Path = typer.Option(Path("outputs"), help="Directory to store generated files."),
) -> None:
    """Generate an image with ByteDance-Seedream-4.0."""

    config = _load_config()
    client = ByteDanceClient(config)
    extras_payload = _parse_json_option(extras)

    saved, urls, response = client.generate_seedream_image(
        prompt,
        negative_prompt=negative_prompt,
        aspect_ratio=aspect_ratio,
        cfg_scale=cfg_scale,
        steps=steps,
        seed=seed,
        extras=extras_payload,
        output_dir=output_dir,
    )

    _display_generation_result(saved, urls, response)


@app.command()
def generate_video(
    prompt: str = typer.Argument(..., help="Text prompt describing the desired video."),
    model: str = typer.Option("pro", case_sensitive=False, help="Either 'pro' or 'fast'."),
    duration: Optional[float] = typer.Option(None, help="Desired duration in seconds."),
    resolution: Optional[str] = typer.Option(None, help="Resolution hint (e.g. 720p, 1080p)."),
    extras: Optional[str] = typer.Option(
        None,
        help="Additional JSON payload merged into the request (for advanced parameters).",
    ),
    output_dir: Path = typer.Option(Path("outputs"), help="Directory to store generated files."),
) -> None:
    """Generate a text-to-video clip with ByteDance Seedance."""

    config = _load_config()
    client = ByteDanceClient(config)
    extras_payload = _parse_json_option(extras)

    saved, urls, response = client.generate_seedance_video(
        prompt,
        model=model.lower(),
        duration=duration,
        resolution=resolution,
        extras=extras_payload,
        output_dir=output_dir,
    )

    _display_generation_result(saved, urls, response)


@app.command()
def image_to_video(
    image_path: Path = typer.Argument(
        ..., exists=True, file_okay=True, readable=True, help="Path to the source image."
    ),
    prompt: Optional[str] = typer.Option(None, help="Optional guiding prompt."),
    duration: Optional[float] = typer.Option(None, help="Target duration for the resulting clip."),
    extras: Optional[str] = typer.Option(
        None,
        help="Additional JSON payload merged into the request (for advanced parameters).",
    ),
    output_dir: Path = typer.Option(Path("outputs"), help="Directory to store generated files."),
) -> None:
    """Animate a still image using ByteDance Seedance Lite I2V."""

    config = _load_config()
    client = ByteDanceClient(config)
    extras_payload = _parse_json_option(extras)

    saved, urls, response = client.generate_seedance_image_to_video(
        image_path,
        prompt=prompt,
        duration=duration,
        extras=extras_payload,
        output_dir=output_dir,
    )

    _display_generation_result(saved, urls, response)


def _parse_json_option(value: Optional[str]) -> Optional[dict]:
    if not value:
        return None
    try:
        parsed = json.loads(value)
        if not isinstance(parsed, dict):
            raise ValueError("Payload must be a JSON object.")
        return parsed
    except json.JSONDecodeError as exc:
        raise typer.BadParameter(f"Invalid JSON: {exc}") from exc


def _display_generation_result(saved: list[Path], urls: list[str], response: dict) -> None:
    if saved:
        rich_print("[green]Saved files:[/green]")
        for path in saved:
            rich_print(f"  • {path}")
    if urls:
        rich_print("[cyan]Remote URLs (download manually if required):[/cyan]")
        for url in urls:
            rich_print(f"  • {url}")

    rich_print("[magenta]Raw response:[/magenta]")
    console.print_json(data=response)


if __name__ == "__main__":
    app()
