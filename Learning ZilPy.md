# Learning ZilPy

**English** | [日本語](ZilPy学習ガイド%20(Learning%20ZilPy).md)

— OR —

**A Practical Guide to Writing Interactive Fiction with a Python Subset and Runtime Functions**

> This book is restructured as a guide for reading, writing, running, and compiling Interactive Fiction (IF) in **ZilPy** (a subset of Python + adventure game runtime functions), based on the structure and learning progression of Infocom's classic primer *Learning ZIL* (1989).
>
> **Note on Terminology and Scope**:
> - Strictly speaking, **the language subset that ZilPych (`../zilpych_develop`) can compile to intermediate-language binaries** is called **`zilpy-core`**, though **throughout this guide it is simply referred to as `zilpy` (or ZilPy)**.
> - **Extended formats beyond `zilpy-core`** allow you to use more Python language features, but even then, **the game must still be playable using all features of `../zilpy_parser_develop/menu_play.py`**.

---

## Table of Contents

- [Introduction: The Relationship Between ZIL / ZILCH and ZilPy / ZilPych](#introduction-the-relationship-between-zil--zilch-and-zilpy--zilpych)
- [Chapter 1: The Basics](#chapter-1-the-basics)
- [Chapter 2: Creating Rooms](#chapter-2-creating-rooms)
- [Chapter 3: Creating Objects](#chapter-3-creating-objects)
- [Chapter 4: Routines in ZilPy](#chapter-4-routines-in-zilpy)
- [Chapter 5: Simple Action Routines](#chapter-5-simple-action-routines)
- [Chapter 6: Events](#chapter-6-events)
- [Chapter 7: More About ZilPy Code](#chapter-7-more-about-zilpy-code)
- [Chapter 8: The Bigger Picture](#chapter-8-the-bigger-picture)
- [Chapter 9: The Syntax File](#chapter-9-the-syntax-file)
- [Chapter 10: Actors](#chapter-10-actors)
- [Chapter 11: The Describers](#chapter-11-the-describers)
- [Chapter 12: Complicated Stuff](#chapter-12-complicated-stuff)
- [Chapter 13: Screen, Graphics, and Sound](#chapter-13-screen-graphics-and-sound)
- [Chapter 14: Organizing Your ZilPy Files](#chapter-14-organizing-your-zilpy-files)
- [Chapter 15: Running, Transpiling, and Compiling](#chapter-15-running-transpiling-and-compiling)
- [Appendix A: Properties](#appendix-a-properties)
- [Appendix B: Flags](#appendix-b-flags)
- [Appendix C: Common Game Routines](#appendix-c-common-game-routines)
- [Appendix D: ZilPy Runtime Reference](#appendix-d-zilpy-runtime-reference)

---

## Introduction: The Relationship Between ZIL / ZILCH and ZilPy / ZilPych

The system behind Infocom's classic text adventures (*Zork I*, *Planetfall*, *Deadline*, etc.) consists of two parts:

1. **ZIL (Zork Implementation Language)**  
   A language specification for writing adventure games, designed as **a subset of MIT's Lisp-like language MDL + macros + dedicated functions**.
2. **ZILCH**  
   A compiler that takes ZIL source code and compiles it into an intermediate-language binary (a story file) for a virtual machine (the Z-machine).

**ZilPy** and **ZilPych** have a completely symmetrical structure:

1. **ZilPy (Language Specification & Transpiler)**  
   - **ZilPy as a transpiler**: Automatically converts adventure games written in ZIL into readable Python code (and Lua code).
   - **ZilPy as a language specification**: An adventure-game language composed of **"a Python subset + runtime functions (`ZilRuntime` / `ZG`)"** that is produced by transpilation (or written directly by humans). It can be run and debugged directly in Python 3, or played from an LLM via the MCP server (`ZilMcp.py`).
2. **ZilPych (`../zilpych_develop`)**  
   Just like ZILCH for ZIL, a compiler that **compiles adventure games written in ZilPy (Python subset + functions) into intermediate-language binaries**.

| Role | Original Infocom Ecosystem | ZilPy Ecosystem |
|---|---|---|
| Base Language | MDL | Python 3 |
| Adventure Language Spec | **ZIL** (MDL subset + macros + functions) | **ZilPy** (Python subset + runtime functions) |
| Binary Compiler | **ZILCH** (ZIL → intermediate binary) | **ZilPych** (`../zilpych_develop`: ZilPy → intermediate binary) |
| Direct Execution & Debugging | (MDL dev environment / story file interpreter) | Native execution on Python 3 + `ZilRuntime.py` (`zilrt/`) |
| Cross-Conversion | — | Transpile ZIL → ZilPy with `ZilPy.py` |

### `zilpy-core` and Extended Formats (Why Write as a "Python Subset")

ZilPy code runs directly on Python 3, but the language specification has two layers:

1. **`zilpy-core` (referred to simply as `zilpy` in this guide)**  
   **The minimal, strict Python subset + runtime functions that ZilPych (`../zilpych_develop`) can compile into intermediate-language binaries.** Rather than using every Python feature unrestrictedly (arbitrary class hierarchies, external libraries, floating-point numbers, dynamic metaprogramming, etc.), you write within the constraints below.
2. **Extended Format**  
   An extended format that allows using more Python language features when compiling to an intermediate-language binary via ZilPych is not required. However, even when written in the extended format, **the game must be playable using all features of `../zilpy_parser_develop/menu_play.py`** (it must adhere to the runtime conventions assumed by `menu_play.py`, such as state inspection, menu operations, and save/restore).

This guide is based on **`zilpy-core` (referred to as `zilpy` in this guide)**, which is also compatible with ZilPych binary compilation. The main constraints are:

- All shared game state, objects, and routines are declared and referenced through the global namespace **`ZG`**.
- Routines are defined as regular Python functions decorated with **`@ZG.routine('ZIL-NAME')`**.
- Rooms and objects are declared with **`ZG.world.declare_object(...)`**, and state is manipulated via runtime functions such as `MOVE`, `REMOVE`, `FSET`, `FCLEAR`, `GETP`, and `PUTP`.
- Numeric arithmetic stays within 16-bit signed integers (`-32768` to `32767`), using integer division `//`.
- Array-like data structures use the runtime's **`TABLE` / `LTABLE` / `PTABLE` / `ITABLE`** with **`GET` / `PUT` / `GETB` / `PUTB`** rather than raw Python `list` or `dict`.
- Output uses runtime output functions such as **`TELL(...)`** and `CRLF()` instead of `print()`.

As you read through this book, you will naturally learn both how to write in this Python subset and how to design interactive fiction.

---

# Chapter 1: The Basics

## 1.1 The Basic Ingredients

When writing Interactive Fiction (IF) in ZilPy, you primarily work with two kinds of elements: **objects** and **routines**.

- **Objects** fall broadly into two categories:
  - **Rooms**: such as `LIVING_ROOM` in *Zork I*, or `JOES_BAR` in *Leather Goddesses*.
  - **Objects (items)**: such as `LANTERN` (brass lantern) in *Zork I*, or `GOWN` (dressing gown) in *Hitchhiker's Guide*.
  - In ZilPy, both rooms and items are represented internally as `ZObject`s and declared with `ZG.world.declare_object(...)`.
- **Routines** are small Python functions (decorated with `@ZG.routine(...)`) that perform various tasks. There are many kinds, but the first ones to focus on are **action routines**, which are directly attached to rooms or objects.

## 1.2 The Handler

When a player enters input in IF, the game must produce a response:

```text
>HIT UNCLE OTTO WITH THE HAMMER
You knock some sense back into Uncle Otto, and he stops insisting that he's Napoleon Bonaparte.
```

Somewhere, the game decided to print this response. The piece of code that handled and printed the response is called a **handler**. Every input must be handled somewhere; a non-response is always a bug:

```text
>UNCLE OTTO, REMOVE YOUR HAND FROM YOUR SHIRT
>
```

## 1.3 The Parser's Role

Every IF game has a **parser** (`ZG.PARSER()` in `gparser.py` in ZilPy). First, the parser takes the input and checks whether it can understand it. If not, it rejects the input (**parser failure**):

```text
>EXAMINE THE FLEECY CLOUD
[I don't know the word "fleecy."]

>ASK UNCLE OTTO ABOUT MOSCOW AND WATERLOO
[You can't use multiple objects with the verb "ask."]
```

When the parser succeeds, it passes three pieces of information to the rest of the game as global variables (attributes on `ZG`):

- **`ZG.PRSA`** (verb / internal action number)
- **`ZG.PRSO`** (direct object)
- **`ZG.PRSI`** (indirect object)

In the first example, `ZG.PRSA` is `SYMBOL('V?HIT')` (or `V?ATTACK`, etc. as assigned by syntax), `ZG.PRSO` is `ZG.UNCLE_OTTO`, and `ZG.PRSI` is `ZG.HAMMER`.

Not every input has a `PRSI`:

```text
>CALL THE FUNNY FARM
Men in white coats arrive and hustle Uncle Otto into the wagon.
```

Here, `ZG.PRSO` is `ZG.FUNNY_FARM` and `ZG.PRSI` is `False`. Furthermore, inputs that take no objects, such as `YELL`, `PANIC`, or `INVENTORY`, set both `ZG.PRSO` and `ZG.PRSI` to `False`. Note that you can never have a `PRSI` without a `PRSO`, and every valid input always has `ZG.PRSA`.

## 1.4 The Basic Handling Sequence

Once the parser identifies `ZG.PRSA`, `ZG.PRSO`, and `ZG.PRSI`, `ZG.PERFORM()` tries handlers in order to see who will handle the input:

1. First, **`ZG.PRSI`'s action routine** (if it exists) gets the first chance. If it handles the input and returns `True`, turn handling is done.
2. If it did not handle it (returned `False`), **`ZG.PRSO`'s action routine** gets a chance.
3. If that also returns `False`, it falls back to the **verb's default routine** (`V_...`).

Example of how the response differs depending on who handles it:

```text
>HIT THE OAK CHEST WITH THE CROWBAR
The crowbar bends! It appears to be made of rubber, not iron!
  -> (Handled by PRSI's action routine)

The sound of the impact reverberates inside the chest.
  -> (Handled by PRSO's action routine)

Hitting the oak chest accomplishes nothing.
  -> (Handled by the verb's default routine)
```

Verb defaults can only give generic responses. Balancing colorful, custom action routines for important items and scenes while leaving the rest to defaults is the art of IF design.

---

# Chapter 2: Creating Rooms

## 2.1 What a Typical Room Definition Looks Like

Here is how the Living Room from *Zork I* is written in ZilPy:

```python
ZG.world.declare_object('LIVING_ROOM', 'LIVING-ROOM', lambda: {
    'LOC': ZG.ROOMS,
    'DESC': 'Living Room',
    'EAST': ('TO', ZG.KITCHEN),
    'WEST': ('TO', ZG.STRANGE_PASSAGE, 'IF', 'CYCLOPS_FLED', 'ELSE',
             'The wooden door is nailed shut.'),
    'DOWN': ('PER', ZG.TRAP_DOOR_EXIT),
    'ACTION': ZG.LIVING_ROOM_F,
    'FLAGS': ('RLANDBIT', 'ONBIT', 'SACREDBIT'),
    'GLOBAL': ZG.STAIRS,
    'PSEUDO': ('NAILS', ZG.NAILS_PSEUDO, 'NAIL', ZG.NAILS_PSEUDO),
})
```

Let's examine each part:

- **`ZG.world.declare_object(py_name, zil_name, props_factory)`**  
  The first argument is the Python / `ZG` identifier (`'LIVING_ROOM'`), the second is the original ZIL name (`'LIVING-ROOM'`, for debugging and metadata), and the third is a `lambda:` returning the property dictionary.  
  Why wrap it in `lambda:`? Because rooms **cross-reference (circularly reference)** each other—for example, East from Living Room goes to Kitchen, and West from Kitchen goes to Living Room. Wrapping in `lambda:` defers evaluation until `ZG._link()` after all files are declared, safely resolving forward and circular references.
- **`'LOC': ZG.ROOMS`**  
  All rooms are placed inside a special object called `ZG.ROOMS`.
- **`'DESC': 'Living Room'`**  
  The external (short) name displayed whenever the player enters the room. The internal name (`LIVING_ROOM`) and external name (`'Living Room'`) do not need to match.

## 2.2 Exits

Many of a room's properties are exits in each direction (`'NORTH'`, `'SOUTH'`, `'EAST'`, `'WEST'`, `'NE'`, `'NW'`, `'SE'`, `'SW'`, `'UP'`, `'DOWN'`, `'IN'`, `'OUT'`). The ZilPy runtime (`zilrt/exits.py`) supports all five Z-machine-compatible exit types:

1. **UEXIT (Unconditional Exit)**
   ```python
   'EAST': ('TO', ZG.KITCHEN),
   ```
   When the player types `EAST`, they unconditionally move to `ZG.KITCHEN`.

2. **CEXIT (Conditional Exit)**
   ```python
   'WEST': ('TO', ZG.STRANGE_PASSAGE, 'IF', 'CYCLOPS_FLED', 'ELSE',
            'The wooden door is nailed shut.'),
   ```
   If the global variable `ZG.CYCLOPS_FLED` is truthy, the player moves to `ZG.STRANGE_PASSAGE`; otherwise, the `'ELSE'` message is printed.
   - **Important**: Write the global variable name after `'IF'` as a **string `'CYCLOPS_FLED'`**, not `ZG.CYCLOPS_FLED` (it is registered as a `GlobalRef` so its current value is read via `VALUE()` at runtime).
   - `'ELSE'` and its message are optional; if omitted, the default `"You can't go that way."` is used.

3. **FEXIT (Function Exit)**
   ```python
   'DOWN': ('PER', ZG.TRAP_DOOR_EXIT),
   ```
   When the player types `DOWN`, `ZG.TRAP_DOOR_EXIT()` is called. If it returns a destination room object (e.g., `return ZG.CELLAR`), the player moves there; if it returns `False`, the player does not move (the routine should `TELL` why).

4. **NEXIT (Non-Exit)**
   ```python
   'NW': "The soldier at Uncle Otto's front door informs you that only Emperor Bonaparte is allowed through.",
   ```
   You can also write this in tuple form: `'NW': ('SORRY', "...")`. Use this when you want a funnier or more informative custom message than the default for a blocked direction.

5. **DEXIT (Door Exit)**
   ```python
   'SOUTH': ('TO', ZG.GARAGE, 'IF', 'GARAGE_DOOR', 'IS', 'OPEN', 'ELSE',
             'You ought to use the garage door opener.'),
   ```
   Instead of a global variable, this checks whether an object (here `'GARAGE_DOOR'`) has its `'OPENBIT'` flag set. If `'ELSE'` is omitted, the game prints a standard message such as `"You'll have to open the garage door, first."`.

## 2.3 Other Parts of a Room Definition

- **`'ACTION': ZG.LIVING_ROOM_F`**  
  Specifies the action routine attached to this room. By convention, room action routines end in `_F` (or `_FCN`).
- **`'FLAGS': ('RLANDBIT', 'ONBIT', 'SACREDBIT')`**  
  Specifies the initial flags on the room as a tuple (or a single string like `'RLANDBIT'` if there is only one).
  - `'RLANDBIT'`: Indicates a dry-land room.
  - `'ONBIT'`: Indicates a room that is always lit.
  - `'SACREDBIT'`: A *Zork I*-specific flag indicating a room the thief cannot enter.
  - By convention, flag names end in `BIT`.
- **`'GLOBAL': ZG.STAIRS`**  
  Specifies local-global objects visible from this room (use a tuple `(ZG.STAIRS, ZG.CHIMNEY)` for multiple; see Section 7.4).
- **`'PSEUDO': ('NAILS', ZG.NAILS_PSEUDO, ...)`**  
  Defines pseudo-objects that give simple responses without creating full objects (see Appendix A).

---

# Chapter 3: Creating Objects

## 3.1 What an Object Definition Looks Like

Here is how the brass lantern from *Zork I* is defined in ZilPy:

```python
ZG.world.declare_object('LANTERN', 'LANTERN', lambda: {
    'LOC': ZG.LIVING_ROOM,
    'SYNONYM': ('LAMP', 'LANTERN', 'LIGHT'),
    'ADJECTIVE': 'BRASS',
    'DESC': 'brass lantern',
    'FLAGS': ('TAKEBIT', 'LIGHTBIT'),
    'ACTION': ZG.LANTERN_F,
    'FDESC': 'A battery-powered lantern is on the trophy case.',
    'LDESC': 'There is a brass lantern (battery-powered) here.',
    'SIZE': 15,
})
```

## 3.2 Object Properties

- **`'LOC'`**  
  Where the object starts when the game begins. Here it is in `ZG.LIVING_ROOM`. When picked up by the player, its `LOC` becomes `ZG.PLAYER` (or `ZG.PROTAGONIST` / `ZG.ADVENTURER`); when dropped on the floor, its `LOC` becomes that room.
- **`'SYNONYM'` / `'ADJECTIVE'`**  
  Nouns and adjectives the player can use to refer to the object (a string if single, or a tuple if multiple). Every object needs at least one `'SYNONYM'`. In the example above, `lamp`, `lantern`, `light`, `brass lamp`, `brass lantern`, and `brass light` all refer to the lantern. The runtime automatically registers them in the game dictionary.
- **`'DESC'`**  
  The short external name, used by verb defaults (e.g., `I doubt the brass lantern would agree with you.`) and inventory listings.
- **`'FLAGS'`**  
  Flags set at startup. `'TAKEBIT'` means it can be picked up; `'LIGHTBIT'` means it can be turned on and off. When turned on at runtime, `'ONBIT'` is set via `FSET(ZG.LANTERN, Flag('ONBIT'))`.
- **`'ACTION'`**  
  The action routine (`ZG.LANTERN_F`) called whenever the lantern is `ZG.PRSI` or `ZG.PRSO`.
- **`'FDESC'` / `'LDESC'`**  
  `'FDESC'` is the initial description shown before the player has ever touched the object (`'TOUCHBIT'` not set); `'LDESC'` is the description shown after it has been dropped on the floor. If neither is set, `'DESC'` is used in a default message like `"There is a brass lantern here."`.
- **`'SIZE'`**  
  The physical size/weight of the object. If omitted, it defaults to the value set by `PROPDEF('SIZE', 5)` (usually 5).

---

# Chapter 4: Routines in ZilPy

## 4.1 The Basic Parts

Routines are the "muscles" that move the "skeleton" of rooms and objects. In ZilPy, they are defined as Python functions decorated with `@ZG.routine('ZIL-NAME')`:

```python
@ZG.routine('ROUTINE-NAME')
def ROUTINE_NAME(arg1, arg2):
    # routine body
    ...
```

Adding `@ZG.routine(...)` registers the function in the global namespace as `ZG.ROUTINE_NAME` so other modules can call it without circular-import issues (and tells the ZilPych compiler that it is a Z-machine routine).

Let's look at two simple routines:

```python
@ZG.routine('TURN-OFF-HOUSE-LIGHTS')
def TURN_OFF_HOUSE_LIGHTS():
    FCLEAR(ZG.LIVING_ROOM, Flag('ONBIT'))
    FCLEAR(ZG.DINING_ROOM, Flag('ONBIT'))
    return FCLEAR(ZG.KITCHEN, Flag('ONBIT'))


@ZG.routine('INCREMENT-SCORE')
def INCREMENT_SCORE(NUM_l):
    ZG.SCORE = (ZG.SCORE + NUM_l)
    if ZG.SCORE_NOTIFICATION_ON:
        return TELL('Your score has just gone up by ', N, NUM_l, '.', CR)
    else:
        return False
```

Three important points here:

1. **Clear distinction between globals and locals**  
   - ZIL `,SCORE` or `,LIVING-ROOM` (globals, objects, rooms) are prefixed with `ZG.` in ZilPy: **`ZG.SCORE`**, **`ZG.LIVING_ROOM`**.
   - ZIL `.NUM` (local variables and parameters) have no `ZG.` prefix and are ordinary Python local variables.
2. **Avoiding collisions with public runtime names (`_l` suffix)**  
   In the example above, the parameter is named `NUM_l` because `NUM` collides with the runtime format specifier `NUM`. In ZilPy, local variables whose names match public runtime names such as `LOC`, `OBJ`, `NUM`, `C`, or `O` get a `_l` suffix.
3. **Use `Flag('...')` for flags**  
   Pass flags to `FSET` / `FCLEAR` / `FSET_p` using `Flag('ONBIT')` (plain strings like `'ONBIT'` are also accepted for compatibility, but `Flag('ONBIT')` is the standard form).

## 4.2 Calling a Routine

Call routines using `ZG.ROUTINE_NAME(...)`:

```python
@ZG.routine('ROUTINE-A')
def ROUTINE_A():
    TELL('Routine-B is about to be called by Routine-A.', CR)
    ZG.ROUTINE_B()
    return TELL('Routine-B just called by Routine-A.', CR)
```

### Three Kinds of Parameters (Required, Optional, Auxiliary Locals)

ZIL's parameter list `(X "OPT" Y "AUX" Z)` maps naturally to Python:

- **Required parameters**: standard function parameters `def LINE_IN_RHYME(ARG_A, ARG_B):`
- **Optional parameters**: default value `None`, initialized if omitted.
- **Auxiliary local variables (`"AUX"`)**: initialized to `0` or `False` at the top of the function body.

```python
@ZG.routine('RHYME')
def RHYME():
    ARG1 = 0
    ARG2 = 0
    ARG1 = 30
    ARG2 = 'September'
    ZG.LINE_IN_RHYME(ARG1, ARG2)
    ARG1 = 28
    ARG2 = 'February'
    ZG.LINE_IN_RHYME(ARG1, ARG2)


@ZG.routine('LINE-IN-RHYME')
def LINE_IN_RHYME(ARG_A, ARG_B):
    return TELL(N, ARG_A, ' days hath ', ARG_B, ',', CR)
```

Example with an optional parameter:

```python
@ZG.routine('OPEN-DOOR')
def OPEN_DOOR(DOOR, KEY=None):
    TELL('You open the ', D, DOOR)
    if KEY:
        TELL(' with the ', D, KEY)
    return TELL('.', CR)
```

Calling `ZG.OPEN_DOOR(ZG.OAK_DOOR)` prints `"You open the oak door."`, while `ZG.OPEN_DOOR(ZG.OAK_DOOR, ZG.LARGE_RUSTY_KEY)` prints `"You open the oak door with the large rusty key."`.

## 4.3 Conditionals

ZIL's `COND` corresponds to Python's **`if` / `elif` / `else`** in ZilPy:

```python
if predicate_1():
    do_stuff_1()
elif predicate_2():
    do_stuff_2()
elif predicate_3():
    do_stuff_3()
```

To test multiple conditions independently, write separate `if` statements:

```python
if predicate_1():
    do_stuff_1()
if predicate_2():
    do_stuff_2()
```

## 4.4 Exiting a Routine

In IF handlers, **whether a routine returns truthy (handled) or falsy (not handled)** is critical:

- **`return True`** (ZIL `<RTRUE>`): Immediately exits the routine and returns true, telling `PERFORM` that the action routine handled the input.
- **`return False`** (ZIL `<RFALSE>`): Immediately exits the routine and returns false, meaning "this routine didn't handle it; pass it to the next handler."
- **`return 2`** (ZIL `<RFATAL>`): Returns `2` (`ZG.M_FATAL`), indicating a fatal exit (such as aborting the turn).
- **`return value`**: Returns a specific object, integer, string, etc.

```python
@ZG.routine('FIND-FOOD')
def FIND_FOOD():
    FOOD = 0
    if IN_p(ZG.HAM_SANDWICH, ZG.HERE):
        FOOD = ZG.HAM_SANDWICH
    elif IN_p(ZG.CANDY_BAR, ZG.HERE):
        FOOD = ZG.CANDY_BAR
    elif IN_p(ZG.BELGIAN_ENDIVE, ZG.HERE):
        FOOD = ZG.BELGIAN_ENDIVE
    else:
        FOOD = False
    return FOOD
```

> **Note**: Omitting `return` in a Python function returns `None` (which is treated as false). Since `TELL(...)` always returns `True`, `return TELL(...)` is a convenient one-line idiom meaning "print the message and return `True` (handled)."

## 4.5 ZilPy Runtime Instructions

Functions called without `ZG.` in ZilPy code (`FCLEAR`, `FSET`, `MOVE`, `REMOVE`, `RANDOM`, `SAVE`, `QUIT`, `TELL`, etc.) are **runtime functions** corresponding to Z-machine opcodes (ZIL instructions) and built-in macros (imported via `from ZilRuntime import *`).

```python
FCLEAR(ZG.SEARCHLIGHT, Flag('ONBIT'))
LAP_COUNTER = 12
n = RANDOM(100)
SAVE()
QUIT()
```

See Appendix D for the full list of runtime instructions.

---

# Chapter 5: Simple Action Routines

## 5.1 A Simple Object Action Routine

Suppose the `AVOCADO` object has `'ACTION': ZG.AVOCADO_F`. Its action routine `AVOCADO_F` can be written as:

```python
@ZG.routine('AVOCADO-F')
def AVOCADO_F():
    if VERB_p('EAT'):
        REMOVE(ZG.AVOCADO)
        return TELL('The avocado is so delicious that you eat it all.', CR)
    elif VERB_p('CUT', 'OPEN'):
        FSET(ZG.AVOCADO, Flag('OPENBIT'))
        MOVE(ZG.AVOCADO_PIT, ZG.AVOCADO)
        return TELL('You halve the avocado, revealing a gnarly pit.', CR)
    else:
        return False
```

Key elements here:

- **`VERB_p('EAT')` / `VERB_p('CUT', 'OPEN')`**  
  Runtime function corresponding to ZIL's common `<VERB? ...>` macro. Returns `True` if the current verb `ZG.PRSA` matches any of the given verb names (`_p` is the conversion rule for ZIL's trailing `?`).
- **`REMOVE(ZG.AVOCADO)`**  
  Removes the object from the game world (sets its `LOC` to none).
- **`FSET(ZG.AVOCADO, Flag('OPENBIT'))` / `FCLEAR(ZG.IRON_GATE, Flag('OPENBIT'))`**  
  Sets or clears a flag on an object. Do not create an opposite flag like `CLOSEDBIT`; represent open/closed solely with `OPENBIT`.
- **`MOVE(ZG.AVOCADO_PIT, ZG.AVOCADO)`**  
  Moves `AVOCADO_PIT` inside `AVOCADO`.
- **`return TELL(..., CR)`**  
  Prints the text and newline (`CR`) and returns `True` to tell `PERFORM` the input was handled. If none of the conditions match, `return False` passes control to the next handler.

## 5.2 Other Common Predicates

- **Equality (`==`, `in`)**  
  ZIL `<EQUAL? ,HERE ,DRAGONS-LAIR>` becomes `==`, and multi-target `<EQUAL? <LOC ,UNCLE-OTTO> ,PARIS ,WATERLOO>` becomes `in` with a tuple:
  ```python
  if ZG.HERE == ZG.DRAGONS_LAIR:
      ...

  @ZG.routine('IS-OTTO-ON-ELBA?')
  def IS_OTTO_ON_ELBA_p():
      if LOC(ZG.UNCLE_OTTO) in (ZG.PARIS, ZG.WATERLOO):
          return False
      else:
          return True
  ```
- **Truthiness of global / local variables**  
  ```python
  if ZG.CYCLOPS_FLED:
      ...
  if OTTO_TO_SANITORIUM:
      TELL('The van drives away, turning left toward Happy Dale.', CR)
  ```
- **Checking flags: `FSET_p(obj, Flag('...'))`**  
  Be careful not to confuse `FSET` (set) with `FSET_p` (test).
  ```python
  if FSET_p(ZG.AVOCADO, Flag('OPENBIT')):
      ...
  ```
- **Checking containment: `IN_p(obj, container)`**  
  Checks whether `EGGS`'s `LOC` is `BASKET`:
  ```python
  if IN_p(ZG.EGGS, ZG.BASKET):
      ...
  ```
- **Object and room predicates: `PRSO_p(...)`, `PRSI_p(...)`, `ROOM_p(...)`**  
  ```python
  if PRSO_p(ZG.LANTERN, ZG.CANDLES):
      ...
  if ROOM_p(ZG.KITCHEN, ZG.LIVING_ROOM):
      ...
  ```

## 5.3 More Complex Predicates

You can build complex conditions with `not`, `and`, and `or`. Here is a fuller `AVOCADO_F`:

```python
@ZG.routine('AVOCADO-F')
def AVOCADO_F():
    if VERB_p('EAT'):
        if ZG.AVOCADO_POISONED:
            REMOVE(ZG.AVOCADO)
            return TELL('You begin to feel sick.', CR)
        elif (ZG.HERE == ZG.GARDEN_OF_EDEN) and IN_p(ZG.SNAKE, ZG.TREE_OF_KNOWLEDGE):
            MOVE(ZG.APPLE, ZG.HERE)
            return TELL(
                'The avocado is so unappetizing. Suddenly, a seductive voice beckons '
                'from the tree. A moment later, a succulent apple lands at your feet.',
                CR,
            )
        else:
            REMOVE(ZG.AVOCADO)
            MOVE(ZG.AVOCADO_PIT, ZG.PLAYER)
            return TELL('You eat the entire avocado. It was filling, if not tasty.', CR)
    elif (
        VERB_p('THROW')
        and (ZG.HERE == ZG.MIDWAY)
        and (not ZG.BALLOON_POPPED)
        and ZG.HAWKER_AT_CIRCUS_p()
    ):
        MOVE(ZG.AVOCADO, ZG.MIDWAY_BOOTH)
        return TELL(
            'The avocado bounces off the balloon. The hawker sneers, '
            '"You\'d have more luck with a dart, kiddo! Only two bits!"',
            CR,
        )
    elif VERB_p('COOK') and ((ZG.HERE != ZG.KITCHEN) or (not IN_p(ZG.COOKPOT, ZG.OVEN))):
        return TELL("Even a master chef couldn't cook an avocado with what you've got!", CR)
    else:
        return False
```

Because Python supports both single quotes `'...'` and double quotes `"..."`, dialogue containing quotes is easy to write cleanly.

## 5.4 Room Action Routines

Room action routines take an argument **`RARG`** (Room ARGument) indicating why they were called:

- **`ZG.M_LOOK`**: When printing the room description (`LOOK` or on entry). Used for rooms whose description changes dynamically.
- **`ZG.M_ENTER`**: Right after the player enters the room. Used to move objects or print entrance text.

```python
@ZG.routine('CAFETERIA-F')
def CAFETERIA_F(RARG):
    if RARG == ZG.M_LOOK:
        TELL('This is a lunch room, with windows overlooking a loading dock. ')
        if IN_p(ZG.LUNCH_CROWD, ZG.CAFETERIA):
            TELL('Every table is jammed with patrons. ')
        return TELL('The only exit is north.', CR)
    else:
        return False


@ZG.routine('CRYPT-F')
def CRYPT_F(RARG):
    if RARG == ZG.M_ENTER:
        MOVE(ZG.POLTERGEIST, ZG.HERE)
        return TELL(
            'Upon entering the crypt, a cold icy wind cuts through your skin, '
            'and you realize that the dreaded poltergeist is near!',
            CR, CR,
        )
    elif RARG == ZG.M_LOOK:
        return TELL('This is a spooky room...', CR)
    else:
        return False
```

### EXERCISE ONE

Using what you have learned so far, design a small map of about 5 interconnected rooms and about 5 objects, and implement them with `ZG.world.declare_object` and `@ZG.routine`. Write action routines for all objects and at least two rooms.

---

# Chapter 6: Events

## 6.1 Definition

Events that occur over time independently of player input—such as a lamp battery running out, an earthquake, or a murderer appearing—are called **interrupts**. By convention, their routine names start with `I_`.

```python
@ZG.routine('I-OTTO-GOES-NUTS')
def I_OTTO_GOES_NUTS():
    FSET(ZG.UNCLE_OTTO, Flag('LOONYBIT'))
    if IN_p(ZG.UNCLE_OTTO, ZG.HERE):
        return TELL(
            "Sigh; it appears that Uncle Otto's delusion has returned; "
            "he has begun shouting orders to unseen troops.",
            CR,
        )
    else:
        return False
```

## 6.2 How the Interrupt System Works

At the end of every turn where time passes (excluding parser failures and meta-commands like `VERBOSE` or `SCRIPT`), `ZG.CLOCKER()` is called. `CLOCKER` decrements the remaining turn count of queued interrupts and calls any due routines via `APPLY(...)`.

- An interrupt routine that prints something to the player via `TELL` must **`return True`**.
- If it prints nothing, it must **`return False`**.

This is essential so the `WAIT` command (waiting multiple turns) is interrupted properly: when something important happens and `True` is returned, `V_WAIT` stops waiting and returns control to the player.

## 6.3 Queuing Interrupt Routines

To schedule an interrupt, use `ZG.QUEUE` (and in some titles `ENABLE(ZG.QUEUE(...))`):

```python
ZG.QUEUE(ZG.I_SHOOTING_STAR, 10)  # Run in 10 turns
```

- Passing `1` runs it at the end of the current turn (just before the next prompt).
- Passing **`-1`** runs it **every turn** until stopped with `ZG.DEQUEUE(ZG.I_...)` (or `DISABLE`).

Example of a truck interrupt running every turn (`TRUCK_COUNTER` is initialized to 0 as a global):

```python
@ZG.routine('I-TRUCK')
def I_TRUCK():
    ZG.TRUCK_COUNTER = (ZG.TRUCK_COUNTER + 1)
    if ZG.TRUCK_COUNTER == 1:
        MOVE(ZG.TRUCK, ZG.STREET)
        return TELL('A truck begins speeding toward you.', CR)
    elif ZG.TRUCK_COUNTER == 2:
        return TELL('The truck loudly honks its horn.', CR)
    elif ZG.TRUCK_COUNTER == 3:
        if ZG.HERE == ZG.STREET:
            return ZG.JIGS_UP(
                'Since you refuse to move out of the way, '
                'the truck merges you into the pavement.'
            )
        else:  # Player got out of the way
            return TELL(
                'The truck blasts you with hot exhaust fumes as it rumbles past.',
                CR,
            )
    else:  # counter == 4
        ZG.DEQUEUE(ZG.I_TRUCK)
        ZG.TRUCK_COUNTER = 0
        return TELL('The truck vanishes in the direction of Hoboken.', CR)
```

`ZG.JIGS_UP(...)` is a common routine that prints a message and kills the player. Python comments starting with `#` are ignored both at runtime and during ZilPych compilation.

## 6.4 Room M-Ends

At the end of every turn (before `CLOCKER`), the current room's action routine is automatically called with **`ZG.M_END`**. This is handy for atmosphere or events that only happen while the player is in a specific room.

```python
@ZG.routine('AIRPORT-F')
def AIRPORT_F(RARG):
    if RARG == ZG.M_ENTER:
        return ZG.QUEUE(ZG.I_STRAFING, 5)
    elif RARG == ZG.M_LOOK:
        return TELL('You are on the tarmac of an airport runway...', CR)
    elif RARG == ZG.M_END:
        if ZG.BATTLE_BEGUN:
            return ZG.JIGS_UP(
                'The shadow of a bomber sweeps across the airfield. '
                'The tarmac where you were standing is now a giant hole.'
            )
        return TELL('A plane zooms low overhead.', CR)
    else:
        return False
```

---

# Chapter 7: More About ZilPy Code

## 7.1 Math in ZilPy

ZIL used prefix notation (`<+ 4 7>`), whereas ZilPy is a Python subset so you can use familiar **infix notation**:

```python
a = 4 + 7
b = 50 - 10
c = 5 * 12
d = 20 // 4          # Integer division (use // instead of /)
r = ZG.FAT_LADYS_WEIGHT % 10   # Remainder (ZIL's MOD)
expr = (10 + 5) * ((26 // 2) - 5)

ZG.SPACESHIP_TEMP = ZG.SPACESHIP_TEMP - 10
```

Comparisons also use standard Python operators (`==`, `!=`, `<`, `>`, `<=`, `>=`):

```python
if (ZG.POPULATION(ZG.BAR) + ZG.POPULATION(ZG.RESTAURANT) + ZG.POPULATION(ZG.COFFEE_SHOP)) > 100:
    MOVE(ZG.POLICEMAN, ZG.RESTAURANT)
    TELL(
        'A policeman shows up, loudly blowing his whistle. '
        '"Occupancy by more than 100 persons is unlawful and hazardous!" he shouts.',
        CR,
    )
```

> **Important constraint for ZilPych (intermediate-language binary compilation)**:  
> The Z-machine only handles **16-bit signed integers (`-32768` to `32767`)**. Do not use floating-point numbers (`7.5` or results of `/`); always use integer operations (`//`, `%`) and values within the 16-bit range.

## 7.2 Globals and Constants

Game state is stored in `ZG` global variables. In ZilPy, all global variable and constant declarations are placed in **`ZilGlobal.py`** (evaluated lazily via `lambda:`, so declaration order does not matter):

```python
# ZilGlobal.py
from ZilRuntime import *

# Stateful global variables (saved: ZIL <GLOBAL ...>)
ZG.state._declare('SECRET_PASSAGE_OPENED', lambda: False)
ZG.state._declare('SLEEPY', lambda: True)
ZG.state._declare('FUSE_COUNTER', lambda: 0)
ZG.state._declare('NUMBER_OF_MATCHES', lambda: 5)
ZG.state._declare('HERE', lambda: False)

# Constants (immutable: ZIL <CONSTANT ...>)
ZG.const._declare('M_BEG', lambda: 1)
ZG.const._declare('M_ENTER', lambda: 2)
ZG.const._declare('M_LOOK', lambda: 3)
ZG.const._declare('M_END', lambda: 6)
```

Read and write them from routines via normal attribute access:

```python
ZG.PIZZAS_EATEN = ZG.PIZZAS_EATEN + 1
ZG.HERE = ZG.FRONT_PORCH
```

When you need both assignment and its resulting value inside an expression (equivalent to ZIL `<COND (<SETG P-WON <PARSER>> ...)>`), use `ZG._set('P_WON', ZG.PARSER())`.

> **Z-machine limit**: The Python runtime has no limit on the number of global variables, but when compiling to a Z-machine binary with ZilPych, the hardware specification limits **global variables to at most 240**.

## 7.3 The Containment System

ZilPy manages object locations as a parent-child tree:

- `LOC(obj)`: Returns the object's parent (current location), or `False` (internally `None`) if nowhere.
- `IN_p(obj, parent)`: Returns `True` if `obj`'s direct parent is `parent`.
- `MOVE(obj, dest)`: Moves `obj` inside `dest`.
- `REMOVE(obj)`: Removes `obj` from the world (sets its `LOC` to none).

```python
if LOC(ZG.HORSE) in (ZG.STABLE, ZG.BARN, ZG.LARRYS_BEDROOM):
    ...

ZG.GLOWING_ROOM = LOC(ZG.LEAKY_NUCLEAR_WASTE_DRUM)

if IN_p(ZG.PICKLE, ZG.BARREL):
    ...

MOVE(ZG.HORSE, ZG.STABLE)
REMOVE(ZG.HORSE)
MOVE(ZG.GLUE, ZG.OUTPUT_HOPPER)
```

## 7.4 Global Objects and Local-Globals

These are distinct from global *variables*. They let you define objects the player can refer to from anywhere in the game world (or from a specific set of rooms):

- **Global objects (`'LOC': ZG.GLOBAL_OBJECTS`)**  
  Objects referencable from any room, such as the sky, ground, or hands.
- **Local-globals (`'LOC': ZG.LOCAL_GLOBALS`)**  
  Objects referencable only from certain rooms, such as a door between two rooms or a riverbank visible from multiple rooms.

```python
ZG.world.declare_object('RIVER_BANK', 'RIVER-BANK', lambda: {
    'LOC': ZG.LOCAL_GLOBALS,
    'SYNONYM': 'BANK',
    'ADJECTIVE': 'RIVER',
    'DESC': 'river bank',
})
```

To make a local-global visible in a room, add the `'GLOBAL'` property to that room's definition:

```python
'GLOBAL': (ZG.RIVER_BANK, ZG.WATER),
```

> **Note**: Because only a single instance of a global/local-global object exists, you cannot use it for containers or switches whose state differs per room (opening it in one place opens it everywhere).

## 7.5 The Omnipotence of TELL

Almost all text output to the player goes through **`TELL(...)`**. `TELL` accepts any number of arguments—strings, values, and format specifiers (`TellToken`)—prints them left to right, and returns `True`.

```python
# Plain string and newline
TELL('This is just a plain old string.', CR)

# String stored in a global variable
TELL(ZG.CANT_SEE_ANY, 'rainbow here.', CR)

# Routine returning a string
@ZG.routine('PICK-STRING')
def PICK_STRING(OBJ_l):
    if OBJ_l == ZG.DRAGON:
        return 'arty'
    elif OBJ_l == ZG.FOX:
        return 'sly'
    else:
        return 'hungry'

TELL('The animal looks very ', ZG.PICK_STRING(ZG.PRSO), '.', CR)
```

### Common `TELL` Format Specifiers (Tell Tokens)

| Specifier | Meaning | Example | Output Example |
|---|---|---|---|
| `CR` | Newline (`CRLF()`) | `TELL('Hello.', CR)` | `Hello.\n` |
| `D` (`DESC`, `OBJ`, `O`) | Print the following object's `DESC` | `TELL('The ', D, ZG.PRSO, '.', CR)` | `The brass lantern.` |
| `A` (`AN`) | Print `DESC` with indefinite article (`a` / `an`) | `TELL('It looks like ', A, ZG.PRSO, '.', CR)` | `It looks like an apple.` |
| `N` (`NUM`) | Print the following integer in decimal | `TELL('Dial: ', N, ZG.DIAL_SETTING, '.', CR)` | `Dial: 94.` |
| `C` (`CHR`, `CHAR`) | Print a character code (or single character) | `TELL(C, 65, CR)` | `A\n` |

*Note*: Some titles extend `TELL` with custom format tokens (such as definite article `T` respecting `NARTICLEBIT`) via game routines. You can also call `CRLF()` to print only a newline. Most responses end with `CR` so the next prompt `>` does not stick to the same line.

## 7.6 Vehicles

Normally the player (`ZG.PLAYER`)'s `LOC` is a room, but sometimes the player enters or sits on an object such as a boat, balloon, chair, or bed. These are called **vehicles**.

To make an object a vehicle, include `'VEHBIT'` in `'FLAGS'` along with `'CONTBIT'`, `'OPENBIT'`, and `'SEARCHBIT'`. While inside a vehicle, the player's `LOC` is the vehicle object, but because the vehicle itself is in the room, the player remains indirectly in that room while the vehicle's own action routine can intercept inputs.

---

# Chapter 8: The Bigger Picture

## 8.1 The Main Loop

The end of a ZilPy game's main module contains the following startup code:

```python
if __name__ == "__main__":
    ZG._link()
    ZG.GO()
```

1. **`ZG._link()`** evaluates and links all lazily declared `OBJECT` / `ROOM` definitions and all `GLOBAL` / `CONSTANT` declarations in `ZilGlobal.py`, then saves the initial snapshot.
2. **`ZG.GO()`** prints the opening text and version info (`ZG.V_VERSION()`), sets the initial location (`ZG.HERE`), calls `ZG.V_LOOK()`, queues initial interrupts, and finally calls **`ZG.MAIN_LOOP()`**.

Conceptually, `MAIN_LOOP` looks like this:

```python
@ZG.routine('MAIN-LOOP')
def MAIN_LOOP():
    while True:
        if not ZG.PARSER():
            continue
        ZG.PERFORM(ZG.PRSA, ZG.PRSO, ZG.PRSI)
        if ZG.did_time_pass():
            # Run M_END of current room and CLOCKER
            action = GETP(ZG.HERE, 'ACTION')
            if action:
                APPLY(action, ZG.M_END)
            ZG.CLOCKER()
```

If the parser fails, the turn restarts (`continue`); if it succeeds, `ZG.PERFORM` handles the input, and if time passed, the room's `M_END` and `ZG.CLOCKER()` run. This loop continues until `QUIT()` is called (via `V_QUIT` or `JIGS_UP`).

## 8.2 More About PERFORM

In practice, `ZG.PERFORM(A, O=None, I=None)` tries more hooks in sequence than just "PRSI → PRSO → verb default":

1. **`ZG.WINNER`'s action routine**  
   Usually `ZG.WINNER` is `ZG.PLAYER`, but when addressing an NPC, that NPC becomes `ZG.WINNER` (see Chapter 10).
2. **Current room's (`ZG.HERE`) action routine with `ZG.M_BEG`**  
   Used to block or intercept specific actions throughout a room.
   ```python
   @ZG.routine('TORTURE-CHAMBER-F')
   def TORTURE_CHAMBER_F(RARG):
       if (RARG == ZG.M_BEG) and ZG.PLAYER_STRAPPED and VERB_p('TAKE', 'WALK', 'LEAP', 'ATTACK'):
           return TELL("You're strapped to the wall and can't move!", CR)
       else:
           return False
   ```
3. **Verb pre-action (`PRE_...`)**  
   A pre-check routine specified in the syntax definition. For example, if the player tries to `SHOOT` without a gun, you can reject it in one place before per-target handling.
   ```python
   @ZG.routine('PRE-SHOOT')
   def PRE_SHOOT():
       if IN_p(ZG.GUN, ZG.PLAYER):
           return False
       else:
           return TELL("You don't have a gun!", CR)
   ```
4. **`ZG.PRSI`'s action routine** (if present)
5. **`ZG.PRSO`'s action routine** (if present; a container's `CONTFCN` may also run here)
6. **Verb default routine (`V_...`)**

## 8.3 Calling PERFORM Directly

To avoid duplicating code, you can call `ZG.PERFORM(...)` directly from inside an action routine as another verb. Pass **`SYMBOL('V?VERB-NAME')`** as the first argument:

```python
ZG.PERFORM(SYMBOL('V?LEAP'))
ZG.PERFORM(SYMBOL('V?EAT'), ZG.PIZZA)
ZG.PERFORM(SYMBOL('V?TAKE-FROM'), ZG.CANDY, ZG.BABY)
ZG.PERFORM(ZG.PRSA, ZG.ELVISH_SWORD)
ZG.PERFORM(SYMBOL('V?GIVE'), ZG.PRSI, ZG.PRSO)
```

For example, if `V_SHOOT` is already implemented, `PISTOL_F` handling `FIRE PISTOL AT UNCLE OTTO` can be written as:

```python
@ZG.routine('V-SHOOT')
def V_SHOOT():
    if FSET_p(ZG.PRSO, Flag('ACTORBIT')):
        TELL('An expert shot fells the ', D, ZG.PRSO)
        return ZG.JIGS_UP(
            '. The police arrive, and after a long and lurid trial, you get the chair.'
        )
    else:
        return TELL('The shot ricochets off the ', D, ZG.PRSO, ', almost hitting you.', CR)


@ZG.routine('PISTOL-F')
def PISTOL_F():
    if VERB_p('FIRE') and PRSO_p(ZG.PISTOL):
        ZG.PERFORM(SYMBOL('V?SHOOT'), ZG.PRSI)
        return True  # Very important!
    else:
        return False
```

> **Important**: After calling `ZG.PERFORM(...)` directly, you almost always need to **`return True`**. Because `PERFORM` itself can return `False`, forgetting `return True` causes the outer `PERFORM` to think the input was unhandled and also print `V_FIRE`'s default message.

---

# Chapter 9: The Syntax File

## 9.1 Basic Syntax

Syntax definitions (usually grouped in `gsyntax.py`) tell the parser which English input patterns to accept and which internal actions (`V-...`) to map them to, using the runtime functions `SYNTAX`, `SYNONYM`, `BUZZ`, and `DIRECTIONS`:

```python
DIRECTIONS('NORTH', 'EAST', 'WEST', 'SOUTH', 'NE', 'NW', 'SE', 'SW', 'UP', 'DOWN', 'IN', 'OUT')
BUZZ('A', 'AN', 'THE', 'IS', 'AND', 'OF', 'THEN', 'ALL', 'ONE', 'BUT', 'EXCEPT', '.', ',')

SYNTAX('EAT', 'OBJECT', '=', 'V-EAT')
SYNTAX('SLICE', 'OBJECT', '=', 'V-CUT')
SYNTAX('INVENTORY', '=', 'V-INVENTORY')
```

As in `SYNTAX('SLICE', 'OBJECT', '=', 'V-CUT')`, the input verb (`SLICE`) and internal action (`V-CUT` → `VERB_p('CUT')`) do not have to match.

## 9.2 Prepositions in Syntax

Place prepositions directly as string arguments:

```python
SYNTAX('LOOK', 'THROUGH', 'OBJECT', '=', 'V-LOOK-INSIDE')
SYNTAX('LOOK', 'UNDER', 'OBJECT', '=', 'V-LOOK-UNDER')
SYNTAX('WALK', 'THROUGH', 'OBJECT', '=', 'V-WALK-THROUGH')
```

## 9.3 Syntax with Indirect Objects

When two `OBJECT`s appear, the first becomes `ZG.PRSO` and the second becomes `ZG.PRSI`:

```python
SYNTAX('GIVE', 'OBJECT', 'TO', 'OBJECT', '=', 'V-GIVE')

# Syntax family for the same verb (from simple to complex)
SYNTAX('GET', 'OBJECT', '=', 'V-TAKE')
SYNTAX('GET', 'IN', 'OBJECT', '=', 'V-ENTER')
SYNTAX('GET', 'OUT', 'OBJECT', '=', 'V-EXIT')
SYNTAX('GET', 'OBJECT', 'WITH', 'OBJECT', '=', 'V-TAKE-WITH')
```

## 9.4 Pre-actions

Specify `'PRE-...'` right after `'V-...'` following `'='`:

```python
SYNTAX('SHOOT', 'OBJECT', '=', 'V-SHOOT', 'PRE-SHOOT')
```

Be sure to specify the same pre-action (`PRE-SHOOT`) consistently on all syntaxes sharing the same internal action (`V-SHOOT`).

## 9.5 The FIND Feature

Placing a `('FIND', 'FLAGNAME')` tuple right after `OBJECT` lets the parser automatically fill in a unique object with that flag when the player omits the object (GWIM: Get What I Mean):

```python
SYNTAX('TAKE', 'OBJECT', ('FIND', 'TAKEBIT'), '=', 'V-TAKE')
SYNTAX(
    'ATTACK', 'OBJECT', ('FIND', 'ACTORBIT'), ('ON-GROUND', 'IN-ROOM'),
    'WITH', 'OBJECT', ('FIND', 'WEAPONBIT'), ('HELD', 'CARRIED', 'HAVE'),
    '=', 'V-ATTACK',
)
```

Also, when you want a "verb + preposition only" command like `LOOK UP` to omit its object, you can use the classic Infocom `ROOMSBIT` (or `KLUDGEBIT`) technique:

```python
SYNTAX('LOOK', 'UP', 'OBJECT', ('FIND', 'ROOMSBIT'), '=', 'V-LOOK-UP')

@ZG.routine('V-LOOK-UP')
def V_LOOK_UP():
    if PRSO_p(ZG.ROOMS):
        return TELL('You stare up at the sky until you get a stiff neck.', CR)
    else:
        return TELL("You can't look up ", A, ZG.PRSO, '!', CR)
```

## 9.6 Syntax Tokens

Right after `OBJECT`, you can place a tuple of tokens specifying search scope and possession requirements:

```python
SYNTAX('GIVE', 'OBJECT', ('HAVE',), 'TO', 'OBJECT', ('ON-GROUND', 'IN-ROOM'), '=', 'V-GIVE')
```

- `'HAVE'`: The player must be holding the object.
- `'TAKE'`: Attempts an implicit take if not held.
- `'MANY'`: Allows multiple objects, as in `TAKE ALL` or `EXAMINE SALT AND PEPPER`.
- `'EVERYWHERE'`: Allows referencing objects not in the current room.
- `'ON-GROUND'`, `'IN-ROOM'`, `'HELD'`, `'CARRIED'`: Fine-grained search scope specifiers.

## 9.7 Synonyms

To group words with the same meaning, use `SYNONYM(...)` (or part-of-speech-specific `VERB_SYNONYM`, `PREP_SYNONYM`, `ADJ_SYNONYM`, `DIR_SYNONYM`):

```python
SYNONYM('NORTH', 'N')
SYNONYM('INVENTORY', 'I')
SYNONYM('ATTACK', 'FIGHT', 'HURT', 'INJURE', 'HIT')
PREP_SYNONYM('UNDER', 'BENEATH', 'BELOW')
ADJ_SYNONYM('LARGE', 'BIG', 'GREAT', 'HUGE')
```

## 9.8 "Switch" Syntax

For syntaxes with reversed object order like `GIVE RAZOR TO DUCK` vs. `GIVE DUCK RAZOR`, swap them in `V-SGIVE` and forward to `ZG.PERFORM`:

```python
SYNTAX('GIVE', 'OBJECT', 'TO', 'OBJECT', '=', 'V-GIVE')
SYNTAX('GIVE', 'OBJECT', 'OBJECT', '=', 'V-SGIVE')

@ZG.routine('V-SGIVE')
def V_SGIVE():
    ZG.PERFORM(SYMBOL('V?GIVE'), ZG.PRSI, ZG.PRSO)
    return True
```

---

# Chapter 10: Actors

## 10.1 Defining Actors

NPCs in the game (such as the thief, Mr. Baxter, or Floyd) are called **actors**. Define them like ordinary objects with `ZG.world.declare_object` and set `'ACTORBIT'` (or `'PERSONBIT'` in later titles) in `'FLAGS'`. If their inventory should be inspectable, also add `'OPENBIT'`, `'CONTBIT'`, and `'SEARCHBIT'`.

## 10.2 Talking to Actors

When the player says `>SERGEANT DUFFY, PUT THE HANDCUFFS ON MOE`, the parser first handles `TELL DUFFY`, switching `ZG.WINNER` to `ZG.DUFFY`, and then executes `PUT-ON HANDCUFFS MOE`. At that time, `DUFFY_F` is called with `ZG.M_WINNER` (and `ZG.WINNER == ZG.DUFFY`):

```python
@ZG.routine('DUFFY-F')
def DUFFY_F(ARG=None):
    if ARG == ZG.M_WINNER:
        if VERB_p('PUT-ON') and PRSO_p(ZG.HANDCUFFS):
            return TELL('Sgt. Duffy arrests the ', D, ZG.PRSI, '.', CR)
        elif VERB_p('ANALYZE'):
            REMOVE(ZG.DUFFY)
            ZG.QUEUE(ZG.I_DUFFY_RETURNS, 20)
            return TELL('Duffy exits, saying "I\'ll have to take this to the lab."', CR)
        else:
            # Catch-all clause: prevents falling through to general verb routines
            return TELL('"Sorry, detective. My expertise extends only to police work."', CR)
    else:
        return False
```

If you forget the final `else:` (catch-all), `DUFFY, HIT MRS. ROBNER` would fall through and execute as if the player hit Mrs. Robner themselves, so always include it.

---

# Chapter 11: The Describers

## 11.1 Definition and the `LOOK` Flow

The routines that describe the current room and the visible objects in it are called **describers**. When the player types `LOOK` or moves via `ZG.GOTO(room)`, two main routines are called:

1. **`ZG.DESCRIBE_ROOM()`** (the room's name and description)
2. **`ZG.DESCRIBE_OBJECTS()`** (objects in the room and contents of containers)

## 11.2 `DESCRIBE_ROOM`

1. If the room is dark, it prints that it is too dark to see and returns.
2. If lit, it prints the room's `'DESC'` (title).
3. On first visit (no `'TOUCHBIT'`), in `VERBOSE` mode, or on an explicit `LOOK`, it prints the room's `'LDESC'` if present; otherwise it calls the room's `'ACTION'` routine with `ZG.M_LOOK`.

## 11.3 `DESCRIBE_OBJECTS`

Visible objects in a room are described in the following priority order:

1. **`'DESCFCN'`** (dynamic description routine) or **`'FDESC'`** (initial untouched description, active until `'TOUCHBIT'` is set)
2. **`'LDESC'`** (description when on the floor)
3. Default description (`"There is a ... here."` using `'DESC'`)

Objects that cannot be picked up never get `'TOUCHBIT'` set, so use `'LDESC'` rather than `'FDESC'` for them.

## 11.4 Writing `DESCFCN`

For objects whose description changes dynamically, specify `'DESCFCN': ZG.HORN_DESC_F`. The describer first queries whether this routine will describe the object by passing `ZG.M_OBJDESC_p`, and then calls it with `ZG.M_OBJDESC` to print the description (some titles make only a single `M_OBJDESC` call):

```python
@ZG.routine('HORN-DESC-F')
def HORN_DESC_F(ARG):
    if ARG == ZG.M_OBJDESC_p:
        if ZG.HORN_MOUNTED:
            return True   # Describe using this DESCFCN
        else:
            return False  # Fall back to normal description
    elif ZG.HORN_MOUNTED:
        TELL('  A brass bike horn is mounted on the bicycle handlebars.')
        if ZG.HERE == ZG.MAGIC_BIKEPATH:
            TELL(' The horn is glowing with a gentle yellow light.')
        return CRLF()
    else:
        return False
```

## 11.5 The Useful but Dangerous `NDESCBIT` Flag

For objects already mentioned in a room's `'LDESC'` or `M_LOOK` text (e.g., a drinking fountain built into a wall), set `'NDESCBIT'` to prevent a redundant `"You can see a water fountain here."`. However, **if you put `'NDESCBIT'` on a takeable object, you must call `FCLEAR(obj, Flag('NDESCBIT'))` as soon as it is picked up** (otherwise it will remain invisible when dropped in another room).

---

# Chapter 12: Complicated Stuff

## 12.1 Loops

ZIL's `<REPEAT () ...>`, `<RETURN>`, and `<AGAIN>` map to Python's **`while True:`**, **`break`**, and **`continue`**:

```python
CNT = 0
while True:
    TELL('Ha')
    CNT = CNT + 1
    if CNT == 5:
        TELL('!')
        break
    else:
        TELL(' ')
```

To iterate over all contents of a container, use `FIRST_p(container)` (first child) and `NEXT_p(obj)` (next sibling). **Because `MOVE` breaks sibling links, always save `N = NEXT_p(X)` before moving `X`**:

```python
@ZG.routine('EMPTY-CONTAINER')
def EMPTY_CONTAINER(OBJ_l):
    X = FIRST_p(OBJ_l)
    while True:
        if X:
            N = NEXT_p(X)
            MOVE(X, ZG.HERE)
            X = N
        else:
            break
    return TELL('You completely emptied the ', D, OBJ_l, '.', CR)
```

## 12.2 Property Manipulation

Properties of rooms and objects can be read at runtime with **`GETP(obj, prop)`** and updated with **`PUTP(obj, prop, value)`**. In ZilPy, property names (such as ZIL's `,P?SIZE`) are passed as **strings like `'SIZE'`**:

```python
if GETP(ZG.HERE, 'DOWN'):
    TELL('A stair leads to a deeper part of the maze.', CR)

FODDER_SIZE = GETP(ZG.PRSO, 'SIZE')
if FODDER_SIZE > 10:
    TELL('The ', D, ZG.PRSO, " doesn't fit into the cannon.", CR)
else:
    MOVE(ZG.PRSO, ZG.CANNON)
    TELL('The ', D, ZG.PRSO, " falls into the cannon's barrel.", CR)

# Updating properties
PUTP(ZG.OMARS_TENT, 'LDESC', 'This once-fine tent is now ruined.')
PUTP(ZG.PRSO, 'SIZE', 1)
PUTP(ZG.PROTAGONIST, 'ACTION', ZG.HYPNO_CASE_F)
```

## 12.3 Tables

A **table (`Table`)** is a data structure holding a sequence of values. Using runtime table functions instead of Python `list`s preserves Z-machine-compatible byte/word layouts and `REST` offset views, and keeps the code compatible with ZilPych binary compilation:

```python
# Declarations in ZilGlobal.py
ZG.const._declare('MAZE_TABLE', lambda: TABLE(12, 18, 24, 0, 0, 0))
ZG.const._declare('HINTS_LIST', lambda: LTABLE('Hint 1', 'Hint 2', 'Hint 3'))
ZG.state._declare('C_TABLE', lambda: ITABLE('NONE', 180))
```

| Declaration Function | Meaning |
|---|---|
| `TABLE(...)` | Mutable word (2-byte) table, 0-indexed |
| `PTABLE(...)` | Read-only pure table |
| `LTABLE(...)` | Table that automatically stores its element count in index 0 |
| `PLTABLE(...)` | Table combining `PTABLE` and `LTABLE` |
| `ITABLE(...)` | Table initialized to a given size (for input buffers, interrupt tables, etc.) |
| `TBYTE(v)` | Wrapper to store a single element as 1 byte inside a table (ZIL `#BYTE`) |

Reading, writing, and offsetting tables:

```python
val = GET(ZG.MAZE_TABLE, 0)          # Word read (12)
PUT(ZG.MAZE_TABLE, 3, 99)            # Word write
b   = GETB(ZG.P_INBUF, 1)            # Byte read
PUTB(ZG.P_INBUF, 1, 65)              # Byte write
sub = REST(ZG.C_TABLE, 6)            # View advanced by 6 bytes
if INTBL_p(ZG.HERE, ZG.MY_ROOMS, 5): # Is HERE in the first 5 words?
    ...
```

## 12.4 Naming Rules and Python Subset Guidelines

When converting/porting existing ZIL code to ZilPy or writing new ZilPy code, keep these rules in mind:

1. **Identifier conversion rules**
   - Hyphen `-` → underscore `_` (`LIVING-ROOM` → `LIVING_ROOM`)
   - Trailing `?` → `_p` (`FSET?` → `FSET_p`, `VERB?` → `VERB_p`)
   - Leading digit → prepend `_` (`1dungeon.zil` → `_1dungeon.py`)
   - Collision with Python keywords → append `_` (`in` → `in_`, etc.)
   - Local variable colliding with a public runtime name → append `_l` (`LOC` → `LOC_l`, `OBJ` → `OBJ_l`)
2. **Built-in common macros**  
   11 common macros widely used across Infocom titles (`VERB_p`, `PRSO_p`, `PRSI_p`, `ROOM_p`, `BSET`, `BCLEAR`, `BSET_p`, `OPENABLE_p`, `FLAMING_p`, `ABS`, `ENABLE`) are provided as built-in functions in `ZilRuntime` (`RFATAL` is `return 2`).
3. **Python subset principles for ZilPych compatibility**
   - Keep all state in `ZG` (globals), `ZObject` (properties, flags, containment), and `Table`.
   - Avoid user-defined classes, generators, `try/except` control flow, floating-point numbers, and external Python packages.
   - Decorate every routine with `@ZG.routine('...')` and explicitly `return` truth values or return values.

---

# Chapter 13: Screen, Graphics, and Sound

ZilPy runtime functions also cover screen control, text styling, and sound effects from Z-machine version 3 onward:

```python
SPLIT(1)            # Split upper window to 1 line
SCREEN(1)           # Switch output to upper window
CURSET(1, 1)        # Move cursor to (Y=1, X=1)
HLIGHT(2)           # Highlighting such as bold/reverse
CLEAR(-1)           # Clear screen
SCREEN(0)           # Switch back to main window
SOUND(1)            # Play sound effect
```

- **On the Python runtime (`ZilRuntime.py`)**: Because it is designed for stdio (text terminals and MCP), upper-window output, `SOUND`, `HLIGHT`, etc. are safely handled as no-ops (or simplified output) so game logic runs uninterrupted.
- **After ZilPych binary compilation**: Once compiled to a Z-machine intermediate binary, status-line splitting, cursor positioning, highlights, and sound effects work natively on compatible Z-machine interpreters.

---

# Chapter 14: Organizing Your ZilPy Files

## 14.1 Splitting and Importing Modules

ZIL's `<INSERT-FILE "GMACROS">` corresponds to Python's `from gmacros import *` in ZilPy. While you could put everything in one file, splitting by responsibility is standard practice.

Example structure of a main file (e.g., `mygame.py`):

```python
from ZilRuntime import *
import ZilGlobal  # Registers GLOBAL / CONSTANT from all modules

VERSION('ZIP')
PROPDEF('SIZE', 5)
PROPDEF('CAPACITY', 0)
PROPDEF('VALUE', 0)

from gsyntax import *
from dungeon import *
from gglobals import *
from gclock import *
from gmain import *
from gparser import *
from gverbs import *
from actions import *

if __name__ == "__main__":
    ZG._link()
    ZG.GO()
```

## 14.2 Runtime and Generated Files

A ZilPy game directory consists of the following files:

| File / Directory | Role |
|---|---|
| `ZilRuntime.py` + `zilrt/` | Python runtime (objects, tables, dictionary, I/O, saves, etc.) |
| `ZilGlobal.py` | Aggregates `ZG.state._declare` / `ZG.const._declare` across all modules |
| `zilmap.json` | (When transpiled by `ZilPy.py`) Mapping from generated names to original ZIL files and line numbers |
| `gsyntax.py`, `gparser.py`, `gverbs.py`, `gclock.py`, `gmain.py`, `gglobals.py` | **Substrate**: parser, clock, basic verbs, and shared objects |
| `dungeon.py`, `actions.py` (etc.) | **Game-specific files**: your rooms, objects, puzzles, and story |

Splitting game-specific files **geographically (by area)** like *Planetfall*, by **People / Places / Things** like *Deadline*, or **by scene** keeps large projects easy to navigate.

---

# Chapter 15: Running, Transpiling, and Compiling

In the original *Learning ZIL*, Chapter 15 was never written; in the ZilPy ecosystem, **being able to run and debug immediately in Python, transpile from ZIL, and compile to binary with ZilPych in one cohesive workflow** is one of its biggest strengths.

## 15.1 Running Directly as Python

Simply change into the output (or game) directory and run `python`. No external packages are needed.

```powershell
cd out\zork1
python zork1.py
```

- Using `save` / `restore` in-game saves and loads `<game_name>.sav` in the current directory.
- Using **`ZilMcp.py`**, you can expose any transpiled or hand-written ZilPy game as an MCP server (JSON-RPC 2.0) for playtesting or automated verification by AI agents:
  ```powershell
  python ZilMcp.py out/zork1
  ```

## 15.2 Transpiling from Existing ZIL Source to ZilPy

To convert an existing ZIL title (such as MIT-licensed *Zork I*) to ZilPy (Python) code, run `ZilPy.py`:

```powershell
# Convert to Python (ZilPy)
python ZilPy.py -d out\zork1 zork1\zork1.zil

# Or convert to Lua 5.1-compatible code
python ZilPy.py --target lua -d lua\zork1 zork1\zork1.zil
```

Key options:
- `--zil-source`: Embeds the original ZIL source as comments before each routine.
- `--macro-report FILE` / `--name-report FILE`: Outputs reports on macro handling and name resolution.
- `--no-macro-functions`: Inlines all macros instead of turning them into functions.

## 15.3 Compiling to Intermediate Binary with ZilPych (`../zilpych_develop`)

After testing and debugging a game interactively on Python, you can compile ZilPy (Python subset + runtime functions) into a **Z-machine or other intermediate-language binary** using **ZilPych (`../zilpych_develop`)**:

```text
[ZIL Source]  --(ZilPy.py)-->  [ZilPy Source (Python subset + functions)]
                                      │
                   ┌──────────────────┴──────────────────┐
                   ▼                                     ▼
        [Python 3 + ZilRuntime]             [ZilPych (../zilpych_develop)]
       Direct run, debug & MCP               Intermediate binary output
                                             (Z-machine story file, etc.)
```

Recommended development cycle:
1. Start from an existing vanilla shell (`gsyntax.py`, `gparser.py`, `gverbs.py`, `gclock.py`, `gmain.py`, etc.) and write your rooms, objects, and action routines in the ZilPy subset.
2. Run immediately with `python mygame.py` or `ZilMcp.py`, iterating quickly with Python tracebacks and test scripts.
3. Once the design is solid, compile it with ZilPych (`../zilpych_develop`) to distribute and run as an intermediate-language binary on standard interpreters.

### FINAL EXERCISE

Using everything you have learned, implement a mini-game in ZilPy with about 5 rooms, about 5 objects, at least 1 interrupt event (`QUEUE` + `I_...`), and at least 1 conditional or function exit. Once you can playtest it end-to-end directly with `python`, you have taken your first step as a ZilPy Implementor (Imp)!

---

# Appendix A: Properties

Define these as dictionary keys in `ZG.world.declare_object` and read/write them with `GETP(obj, 'NAME')` / `PUTP(obj, 'NAME', val)` (the Z-machine spec limits total properties, including custom ones, to around 64).

- **`'NORTH'`, `'SOUTH'`, `'EAST'`, `'WEST'`, `'NE'`, `'SE'`, `'NW'`, `'SW'`, `'UP'`, `'DOWN'`, `'IN'`, `'OUT'`**: Room exit properties (`('TO', ...)`, `('PER', ...)`, string NEXIT, etc.).
- **`'SYNONYM'`**: Nouns referring to the object (string or tuple).
- **`'ADJECTIVE'`**: Adjectives modifying the object (string or tuple).
- **`'ACTION'`**: Action routine for a room or object (e.g., `ZG.LANTERN_F`).
- **`'DESCFCN'`**: Dynamic description routine for an object.
- **`'CONTFCN'`**: Special container hook (rarely needed).
- **`'GENERIC'`**: Routine to disambiguate ambiguous nouns.
- **`'DESC'`**: Short name (room title, name used by verb defaults).
- **`'SDESC'`**: Property for dynamically overridable `DESC`.
- **`'LDESC'`**: Fixed room description, or object description when on the floor.
- **`'FDESC'`**: Initial description of an object before it is first picked up (`TOUCHBIT` set).
- **`'LOC'`**: Initial parent object (`ZG.ROOMS` for rooms; `ZG.GLOBAL_OBJECTS` / `ZG.LOCAL_GLOBALS` for globals).
- **`'SIZE'`**: Object size/weight (default is usually 5).
- **`'CAPACITY'`**: Container capacity.
- **`'VALUE'` / `'TVALUE'`**: Score awarded on taking/placing/entering.
- **`'GLOBAL'`**: Tuple of local-global objects visible in a room.
- **`'TEXT'`**: String displayed when `READ`.
- **`'PSEUDO'` / `'THINGS'`**: Pseudo-object definitions for simple responses.
- **`'FLAGS'`**: Initial flags (string or tuple).

---

# Appendix B: Flags

Specify initial flags in `'FLAGS'` and manipulate them at runtime with `FSET(obj, Flag('...'))`, `FCLEAR(obj, Flag('...'))`, and `FSET_p(obj, Flag('...'))` (max 32 flags in Z-machine v3, max 48 in v4+).

| Flag | Meaning |
|---|---|
| `TAKEBIT` | Player can pick up and carry the object |
| `TRYTAKEBIT` | Routes implicit takes through the object's action routine |
| `CONTBIT` | Container that can hold other objects |
| `DOORBIT` | Door (can be opened/closed) |
| `OPENBIT` | Door or container is open |
| `SURFACEBIT` | Surface such as a table or shelf (usually combined with `CONTBIT` and `OPENBIT`) |
| `LOCKEDBIT` | Locked |
| `WEARBIT` / `WORNBIT` | Wearable / currently worn |
| `READBIT` | Readable via `READ` |
| `LIGHTBIT` | Can be turned on/off |
| `ONBIT` | Room is lit / object is lit or active |
| `FLAMEBIT` / `BURNBIT` | Is a flame source / is flammable |
| `TRANSBIT` | Transparent; contents are visible even when closed |
| `NDESCBIT` | Skips automatic listing by describers |
| `INVISIBLE` | Invisible to the parser |
| `TOUCHBIT` | Room visited / object moved at least once |
| `SEARCHBIT` | Allows deep searching inside a container |
| `VEHBIT` | Vehicle the player can enter (chair, boat, etc.) |
| `ACTORBIT` / `PERSONBIT` | NPC actor that can be talked to or act |
| `RLANDBIT` | Dry-land room |
| `OUTSIDEBIT` / `RAIRBIT` | Outdoor room / mid-air room |
| `ROOMSBIT` / `KLUDGEBIT` | Fills in `ZG.ROOMS` when the object is omitted in syntax |
| `NALLBIT` | Excludes object from `TAKE ALL` |

---

# Appendix C: Common Game Routines

Representative routines defined in the substrate (`gverbs.py`, `gclock.py`, `gparser.py`, etc.) and called as `ZG.ROUTINE_NAME(...)`:

- **`ZG.GOTO(room)`**: Moves the player to `room` and runs `M_ENTER` and describers.
- **`ZG.DO_WALK(direction)`**: Attempts movement in the given direction (checking locked doors, etc.).
- **`ZG.JIGS_UP(msg)`**: Prints a death message and kills the player.
- **`ZG.THIS_IS_IT(obj)`**: Sets the antecedent of the pronoun `it` (`ZG.P_IT_OBJECT`) to `obj`.
- **`ZG.QUEUE(rtn, ticks)` / `ZG.DEQUEUE(rtn)`**: Schedules or cancels an interrupt routine.
- **`ZG.PICK_ONE(table)`**: Picks one element randomly from a table.
- **`ZG.ROB(src, dst)`**: Moves/empties all contents of an object into `dst`.
- **`ZG.WEIGHT(obj)`**: Recursively computes the total weight of an object and its contents.
- **`ZG.VISIBLE_p(obj)` / `ZG.ACCESSIBLE_p(obj)` / `ZG.HELD_p(obj)`**: Visibility, reachability, and possession checks.
- **`ZG.META_LOC(obj)`**: Recursively finds the room containing `obj`.
- **`ZG.GLOBAL_IN_p(obj, room)`**: Checks whether `obj` is in `room`'s local-globals.
- **`ZG.PERFORM(action, prso=None, prsi=None)`**: Dispatches an action.

---

# Appendix D: ZilPy Runtime Reference

A reference table of the main runtime functions provided by `from ZilRuntime import *` and their corresponding ZIL instructions and constructs.

### Object, Flag, and Property Operations

| ZilPy Function | Original ZIL | Description |
|---|---|---|
| `MOVE(obj, dest)` | `<MOVE .OBJ .DEST>` | Move `obj` into `dest` |
| `REMOVE(obj)` | `<REMOVE .OBJ>` | Remove `obj` from the world (`LOC` becomes none) |
| `LOC(obj)` | `<LOC .OBJ>` | Return current parent object |
| `FIRST_p(obj)` | `<FIRST? .OBJ>` | Return first child object (or `False`) |
| `NEXT_p(obj)` | `<NEXT? .OBJ>` | Return next sibling object (or `False`) |
| `IN_p(obj, parent)` | `<IN? .OBJ .PARENT>` | `True` if `obj`'s parent is `parent` |
| `FSET(obj, Flag('...'))` | `<FSET .OBJ ,BIT>` | Set a flag |
| `FCLEAR(obj, Flag('...'))` | `<FCLEAR .OBJ ,BIT>` | Clear a flag |
| `FSET_p(obj, Flag('...'))` | `<FSET? .OBJ ,BIT>` | `True` if flag is set |
| `GETP(obj, 'PROP')` | `<GETP .OBJ ,P?PROP>` | Get property value |
| `PUTP(obj, 'PROP', val)` | `<PUTP .OBJ ,P?PROP .VAL>` | Set property value |
| `GETPT(obj, 'PROP')` / `PTSIZE(tbl)` | `<GETPT ...>` / `<PTSIZE ...>` | Get property table and its byte length |
| `NEXTP(obj, 'PROP')` | `<NEXTP .OBJ ,P?PROP>` | Get next property name |

### Table Operations

| ZilPy Function | Original ZIL | Description |
|---|---|---|
| `TABLE(...)`, `PTABLE(...)`, `LTABLE(...)`, `PLTABLE(...)`, `ITABLE(...)` | `<TABLE ...>` etc. | Create a table |
| `GET(tbl, i)` / `PUT(tbl, i, v)` | `<GET .T .I>` / `<PUT .T .I .V>` | Word-level read/write |
| `GETB(tbl, i)` / `PUTB(tbl, i, v)` | `<GETB .T .I>` / `<PUTB .T .I .V>` | Byte-level read/write |
| `REST(tbl, n=1)` / `BACK(tbl, n=1)` | `<REST .T .N>` / `<BACK .T .N>` | Return a view offset forward/backward |
| `INTBL_p(val, tbl, cnt)` | `<INTBL? .V .T .C>` | Check if `val` is in the first `cnt` words |

### I/O, Screen, and Sound

| ZilPy Function | Original ZIL | Description |
|---|---|---|
| `TELL(*args)` | `<TELL ...>` | Print strings, values, and format tokens (`CR`, `D`, `A`, `N`, `C`) and return `True` |
| `PRINT(v)` / `PRINTI(s)` / `PRINTD(o)` / `PRINTA(o)` / `PRINTN(n)` / `PRINTC(c)` / `PRINTB(w)` | `<PRINT ...>` etc. | Low-level print instructions |
| `CRLF()` | `<CRLF>` | Print a newline and return `True` |
| `READ(inbuf, lexbuf)` | `<READ .IN .LEX>` | Read a line of input, tokenize, and store in buffers |
| `INPUT(dev=1)` | `<INPUT 1>` | Read a single character (key code) |
| `BUFOUT`, `DIROUT`, `DIRIN`, `HLIGHT`, `SPLIT`, `SCREEN`, `CURSET`, `CLEAR`, `ERASE`, `USL`, `SOUND` | Same names | Screen, stream, status line, and sound control |

### Arithmetic, Control, and Game Management

| ZilPy Function / Syntax | Original ZIL | Description |
|---|---|---|
| `+`, `-`, `*`, `//`, `%`, `&`, `\|` | `<+ ...>`, `<- ...>`, `<MOD ...>` etc. | Integer and bitwise operations |
| `RANDOM(limit)` | `<RANDOM .N>` | Random integer `1..limit` (negative seeds RNG) |
| `BTST(val, mask)` | `<BTST .V .M>` | Bitmask test |
| `APPLY(fn, *args)` | `<APPLY .FN ...>` | Call a routine stored in a variable |
| `VALUE(ref)` | `<VALUE .X>` | Read current global value from a `GlobalRef` |
| `SAVE()` / `RESTORE()` | `<SAVE>` / `<RESTORE>` | Save/restore game state |
| `RESTART()` / `QUIT()` / `VERIFY()` | `<RESTART>` / `<QUIT>` / `<VERIFY>` | Restart, quit, or verify integrity |

### Common Macros (Runtime Built-ins)

| ZilPy Function | Original ZIL | Description |
|---|---|---|
| `VERB_p(*verbs)` | `<VERB? V1 V2 ...>` | Whether `ZG.PRSA` matches any of the verbs |
| `PRSO_p(*objs)` / `PRSI_p(*objs)` | `<PRSO? ...>` / `<PRSI? ...>` | Whether `ZG.PRSO` / `ZG.PRSI` matches any argument |
| `ROOM_p(*rooms)` | `<ROOM? ...>` | Whether `ZG.HERE` matches any of the rooms |
| `BSET(obj, *flags)` / `BCLEAR(obj, *flags)` / `BSET_p(obj, *flags)` | `<BSET ...>` etc. | Batch set, clear, or test any of multiple flags |
| `OPENABLE_p(obj)` / `FLAMING_p(obj)` | `<OPENABLE? ...>` / `<FLAMING? ...>` | Whether openable / lit flame |
| `ABS(n)` / `ENABLE(cint)` | `<ABS .N>` / `<ENABLE .INT>` | Absolute value / enable interrupt entry |
| `return 2` | `<RFATAL>` | Return fatal exit code (`2`) |

### Declaration Built-ins

- `ZG.world.declare_object(py_name, zil_name, props_lambda)`: Declare a room or object
- `ZG.state._declare(name, val_lambda)` / `ZG.const._declare(name, val_lambda)`: Declare a global variable or constant
- `@ZG.routine('ZIL-NAME')`: Register a routine
- `SYNTAX(...)`, `SYNONYM(...)`, `VERB_SYNONYM(...)`, `PREP_SYNONYM(...)`, `ADJ_SYNONYM(...)`, `DIR_SYNONYM(...)`, `BUZZ(...)`, `DIRECTIONS(...)`, `PROPDEF(name, default)`, `VERSION(ver)`: Declare vocabulary, syntax, property defaults, and Z-machine version
- `SYMBOL('V?NAME')`, `Flag('NAME')`, `Direction('NAME')`: Reference action symbols, flags, and direction constants
