# mark-calculator

A simple cli tool designed to help calculate the required marks for each of your university modules to reach a target overall grade. It takes into account the credit weighting of each module & completed tests that account for a % of the module grade, allowing you to easily determine what grade you need in each module to achieve your target grade.

## Usage

You can easily start the app using docker, like so

```bash
docker run --rm -v mark-calculator:/app/data mark-calculator
```
> I would recommend using an alias so that you do not need to run the entire command each time, to do this add the following to either `~/.bashrc` or `~/.zshrc` depending on your shell.
> ```bash
> alias mark-calculator="docker run --rm -v mark-calculator:/app/data mark-calculator"
> ```
> All examples documented below use this alias.

<br>If you have python installed, you can also just run

```bash
python3 main.py
```

from within the root directory.<br><br>

First, you will need to add your modules - add all modules, including ungraded ones.

The `--grades` flag and the `--weights` flag are the corresponding test scores as well as the weighting they are to the overall module, so for example, if you have a module with two tests - which are equally weighted - with scores of 65 and 70 you would do the following:

```bash
mark-calculator add --name="My module" --credits=20 --grades=65,70 --weights=0.5,0.5
```

If your module has not received a grade, do not add the `--grades` flag - likewise if you have uncompleted tests do not add them. To consider the remaining uncompleted test scores, make sure to add the accurate weight for the uncompleted grades.

If you want to remove a module after adding one, run the following

```bash
mark-calculator remove --name="My module"
```
<br>
Once all modules have been added, you can run the file with no command prefix, like so

```bash
mark-calculator --target=70
```

where `--target` is the overall target grade you wish to achieve for the entire year.
<br><br>
If you want to review grades on added modules and also review your overall current grade, you can use the following command
```bash
mark-calculator list
```

For all commands and flags, run `--help`

## Sheffield degree classification

Keep completed Year 2 marks in `data/scores.csv`. To enable degree calculations, create `data/year3.csv` alongside it with the header `name,credits,grade,weight`. For Docker, create the file in the mounted data volume. Once it exists, `add` and `remove` edit Year 3. Enter all modules, including ungraded ones, so the credit totals are correct.

```bash
mark-calculator list
mark-calculator --target=70
```

`list` shows qualifying credits and estimates the classification once both years are complete. The target command compares the exact goal with the standard and borderline routes to a First. Use `--target=60` for a 2:1.

The calculator uses [Sheffield’s standard bachelor’s rules](https://sheffield.ac.uk/media/20131/download#page=38). Year 2 contributes 33.3% and Year 3 contributes 66.7%. A borderline uplift requires at least half of all contributing credits at the higher threshold. Only completed modules count towards that threshold. Check programme-specific award requirements separately.

## Predicted marks

```bash
mark-calculator predict COM3610=80 MGT388=75
mark-calculator predict --target=70
mark-calculator predict --clear COM3610
mark-calculator predict --clear-all
```

Use a module code or quote the full name, for example `mark-calculator predict "My module=72"`. Each prediction is a final module percentage. Repeat a code to update it. Run `mark-calculator predict` to see the saved forecast, including the effect on borderline credits.

Predictions live beside the active CSV in a separate `.predictions.json` file. Ordinary `list` and `--target` commands use recorded marks only. A completed module always uses its actual result. For a partly graded module, the prediction must still be possible given the marks already earned.

## Install

If you have python installed, you do not need to install anything, just ensure you are using python 3.13.x otherwise there may be unintended side effects.

To easily get started without python, you can use docker. Firstly, you need to build the image by running the following command in the root directory:

```bash
docker build -t mark-calculator .
```

Once completed, you can simply [get started](#usage).

## Todo

- Add a "confidence" score for each module, so you can apply weighting to each one based on how well you think you can do
