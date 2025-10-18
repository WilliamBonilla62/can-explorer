<h1 align="center">
  <a href="https://github.com/tbruno25/can-explorer">
    <!-- Please provide path to your logo here -->
    <img src="https://github.com/Tbruno25/can-explorer/raw/main/docs/images/logo.png" alt="Logo" width="200" height="200">
  </a>
</h1>

<div align="center">
  can-explorer
  <br />
  <a href="https://github.com/tbruno25/can-explorer/issues/new?assignees=&labels=bug&template=01_BUG_REPORT.md&title=bug%3A+">Report a Bug</a>
  ·
  <a href="https://github.com/tbruno25/can-explorer/issues/new?assignees=&labels=enhancement&template=02_FEATURE_REQUEST.md&title=feature%3A+">Request a Feature</a>
  ·
  <a href="https://github.com/tbruno25/can-explorer/issues/new?assignees=&labels=question&template=04_SUPPORT_QUESTION.md&title=support%3A+">Ask a Question</a>
</div>

<div align="center">
<br/>


[![PyPI version](https://img.shields.io/pypi/v/can-explorer?color=mediumseagreen)](https://pypi.org/project/can-explorer/)
[![Python Versions](https://img.shields.io/pypi/pyversions/can-explorer?color=mediumseagreen)](https://pypi.org/project/can-explorer/)
[![Stars](https://img.shields.io/github/stars/tbruno25/can-explorer?color=mediumseagreen)](https://github.com/Tbruno25/can-explorer/stargazers)
</div>

---

## About

`can-explorer` is a CAN bus visualization tool designed to aid in reverse engineering.

![Demo](https://github.com/Tbruno25/can-explorer/raw/main/docs/images/demo.gif)

### How does this help me?
By continuously plotting all payloads for each CAN id, spotting trends that correspond to a specific action can become signicantly easier to identify. 

Please refer to this [prior article](https://tbruno25.medium.com/car-hacking-faster-reverse-engineering-using-canopy-be1955843d57) I wrote for a working example of how this approach can be used to find which id includes speedometer data.


### Built With


[![DearPyGui](https://github.com/Tbruno25/can-explorer/raw/main/docs/images/dearpygui-logo.png)](https://github.com/hoffstadt/DearPyGui)
[![PythonCan](https://github.com/Tbruno25/can-explorer/raw/main/docs/images/pythoncan-logo.png)](https://github.com/hardbyte/python-can)

## Getting Started

### Changes in this fork

This repository is a fork of the original can-explorer project with the following notable changes implemented so far:

- Added support for loading DBC files so signal-level decoding is available (see `src/dbc_loader.py`).
- Added a new "Signals" tab in the GUI so you can view and plot individual signals instead of only raw CAN message payloads.
- Adjusted the runtime/install workflow: this fork is intended to be built and installed locally (for example with conda or by installing from source) rather than being installed via `pipx` or a published pip package. This makes local DBC handling and extra dependencies easier to manage.

If you'd like these changes upstreamed, create a PR to the original project with a summary of the changes and tests/docs demonstrating the new behavior.

### Installation (conda / local build)

Because this fork includes extra local-only features (DBC handling and GUI changes) and may rely on native dependencies, the recommended installation method is to build and install locally in a conda environment. The steps below describe a minimal workflow.

1. Create and activate a conda environment (Python 3.10+ recommended):

```bash
conda create -n can-explorer python=3.10 -y
conda activate can-explorer
```

2. Install runtime dependencies. If you use conda-forge, prefer that channel for binary packages (DearPyGui, python-can, etc.):

```bash
conda install -c conda-forge dearpygui python-can numpy -y
```

3. Install the package from source (editable/development install):

```bash
pip install -e .
```

This installs the package in editable mode so you can continue developing locally. If you prefer a non-editable install, run `pip install .` instead.

Notes:
- If you hit issues with binary GUI or platform-specific packages, consult the package's conda-forge pages or install the system-level dependencies they require.
- You can also use pip for additional Python-only packages inside the activated conda environment, but initial GUI/native packages are usually easier via conda.

## Usage

After installation you can launch the GUI in one of the following ways:

```bash
can-explorer
```

```bash
python3 -m can_explorer
```

Before starting the viewer, navigate to the Settings tab and input your interface adapter configuration to create a bus instance. Please refer to the [python-can docs](https://python-can.readthedocs.io/en/stable/index.html) for more information about supported interfaces.

This fork adds a Signals tab to the GUI which lets you load a DBC file and explore decoded signals directly. To run in demo mode (simulated CAN traffic), the demo flag is still supported:

```bash
can-explorer --demo
```

## Support

Reach out to the maintainer at one of the following places:
- [GitHub issues](https://github.com/tbruno25/can-explorer/issues/new?assignees=&labels=question&template=04_SUPPORT_QUESTION.md&title=support%3A+)
- Contact options listed on [this GitHub profile](https://github.com/tbruno25)

If you want to say **thank you** or/and support active development of can-explorer consider adding a [GitHub Star](https://github.com/tbruno25/can-explorer) to the project.


## Contributing

Please read [our contribution guidelines](docs/CONTRIBUTING.md)

For a full list of all authors and contributors, see [the contributors page](https://github.com/tbruno25/can-explorer/contributors).

## License

This project is licensed under the **GNU General Public License v3**.

See [LICENSE](LICENSE) for more information.
