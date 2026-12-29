# AI_Local_Basalt

A Windows GUI (PySide6/QML) for running local AI models with **Strata** or **Basalt** and using them with Claude Code.

- Pick a model: Qwen4 35B, Gemma 4 26B or Inkling 2 Mini on Basalt, Qwen4 35B compact on Strata
- Start and stop the model server, then open Claude Code against it (or against the online models)
- Check of free RAM and VRAM before a server starts, with optional unloading of ComfyUI models
- Live dashboard: model, experts, slots, hardware and security

See [help.html](help.html) for installation and usage (download it and open it in a browser).

The engines and model files are **not** part of this repository.

## License

[MIT](LICENSE). Basalt and Strata are separate projects with their own licenses.
