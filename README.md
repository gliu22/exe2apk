# exe2apk

**Bring your old Windows games back to life on Android.**
Not a converter: Claude reads the old game's code and rebuilds it.

[中文](#中文)

A skill for [Claude](https://claude.com/claude-code) that helps you turn an old Windows game, with no source code,
into a native Android app. Claude reads the program's own code, writes the rules down and rebuilds the game in Java
with touch controls. It does not emulate Windows.

**No game is included.** You need your own copy of the game you want to port.

## What is inside

- **A method**: unpack, read the rules, build, review, then a short test by a person.
- **Tools** (plain Python): find texts, code and tables in an exe, help convert its pictures and sounds, and run the
  original's own code to compare it with the port.
- **A small starter app** that builds without Gradle, with a robot player and checks for text and pictures out of
  place, results that show before their cause, states (frozen, chosen, damaged) that cannot be seen, things wrongly
  kept or lost when a game ends, new games that are alike or different where the original's are not, and saves that
  forget something.
- **Guides** for touch controls and for publishing your code without the game's files.

## Install

For Claude Code:

```bash
git clone https://github.com/gliu22/exe2apk.git
mkdir -p ~/.claude/skills
cp -R exe2apk/exe2apk ~/.claude/skills/
```

For the Claude app: zip the inner `exe2apk` folder and upload it where you manage your skills.

Then put your game in a folder and ask: *"Port this Windows game to Android"*.

## You need

- Python 3, a JDK, and the Android SDK (build-tools 34.0.0 and platform android-34)
- `objdump` from LLVM (on a Mac it comes with Apple's command line tools)
- A 32-bit Windows game with flat (2D) pictures. 16-bit, .NET, Unity, Flash, Director and Visual Basic games need other
  tools, and a 3D game needs its own drawing code.

## How far it is tested

It comes from one finished port, a late-1990s role-playing game, and one battle of a large turn-based strategy game, both
made on a Mac. The advice for other kinds of games and the phone test script (`phone_check.sh`) have not been tried yet.
Reports and fixes are welcome: please open an issue.

## Please note

Only use it on games you own, and check the law where you live. Don't publish a game's art, music, text or program, or
an app that contains them. The skill was written with AI. It is not made or endorsed by Anthropic.

Licence: [MIT](LICENSE)

## 中文

**让你的老 Windows 游戏在安卓上重生。** 它不是转换器：Claude 会读懂老游戏的代码，再重新做一遍。

这是一个给 [Claude](https://claude.com/claude-code) 用的技能（skill），帮你把没有源代码的老 Windows 游戏做成原生安卓应用。
Claude 会读懂原程序的代码，把规则写下来，再用 Java 重新做出游戏，并配上触屏操作。它不是模拟器。

**这里不包含任何游戏。** 你需要有自己的游戏。

**里面有什么**

- 一套方法：拆包、读规则、制作、检查，最后由人试玩一会儿
- Python 工具：找出 exe 里的文字、代码和数据表，帮助转换图片和声音，还能运行原版的代码来和新版对比
- 一个可以直接编译的小项目，带自动玩游戏的机器人，并检查文字和图片有没有错位、效果有没有提前出现、状态（冰冻、选中、损坏）有没有画出来、游戏结束后该留的东西有没有留下、新开的游戏该随机的有没有随机（该固定的有没有固定）、存档有没有漏东西
- 触屏操作的建议，以及怎样只公开代码、不公开游戏文件

**安装**：Claude Code 用上面 Install 里的命令。Claude 应用则把里面的 `exe2apk` 文件夹压缩成 zip，
在管理技能的地方上传。然后把游戏放进一个文件夹，对 Claude 说：“把这个 Windows 游戏移植到安卓”。

**需要**：Python 3、JDK、Android SDK（build-tools 34.0.0 和 android-34）、LLVM 的 `objdump`，以及一个 32 位的 2D Windows 游戏（3D 游戏要另写画面代码）。

**测试情况**：在 Mac 上完成过一个九十年代末的角色扮演游戏，以及一个大型回合制策略游戏的一场战斗。其他类型游戏的建议和手机测试脚本还没有试过。
有问题请开 issue。

**请注意**：只用于你自己拥有的游戏，并遵守当地法律。不要公开游戏的图片、音乐、文字、程序，或包含这些内容的应用。
本技能由 AI 协助编写，与 Anthropic 官方无关。许可证：[MIT](LICENSE)
