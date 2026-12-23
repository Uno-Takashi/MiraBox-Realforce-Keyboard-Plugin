# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                                        |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|------------------------------------------------------------ | -------: | -------: | -------: | -------: | ------: | --------: |
| src/realforce\_keyboard/adapters/hid/gateway.py             |      106 |        4 |       16 |        1 |     96% |93-94, 117-\>119, 157-158 |
| src/realforce\_keyboard/adapters/hid/transport.py           |      145 |        6 |       30 |        1 |     96% |86-87, 99-100, 109-110, 198-\>exit |
| src/realforce\_keyboard/adapters/render/pictures.py         |      104 |        0 |       20 |        1 |     99% | 135-\>138 |
| src/realforce\_keyboard/adapters/render/themes.py           |       23 |        1 |        2 |        1 |     92% |        29 |
| src/realforce\_keyboard/adapters/simulator/keyboard.py      |      136 |        1 |       48 |        3 |     98% |90-\>exit, 129, 159-\>exit |
| src/realforce\_keyboard/adapters/streamdock/actions/keys.py |       35 |        2 |        4 |        0 |     95% |     47-48 |
| src/realforce\_keyboard/application/monitor.py              |      549 |       16 |      150 |        6 |     97% |116, 211-212, 270, 389-\>exit, 411-\>413, 461-462, 470-471, 567, 667-669, 673-675, 693 |
| src/realforce\_keyboard/application/ports.py                |       24 |        1 |        0 |        0 |     96% |        62 |
| src/realforce\_keyboard/main.py                             |       52 |        0 |        4 |        1 |     98% |   60-\>63 |
| **TOTAL**                                                   | **2266** |   **31** |  **558** |   **14** | **98%** |           |

35 files skipped due to complete coverage.


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2FUno-Takashi%2FMiraBox-Realforce-Keyboard-Plugin%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.