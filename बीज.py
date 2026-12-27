"""बीज: Python पर चलने वाली हिंदी प्रोग्रामिंग भाषा।
हर पंक्ति को Python की एक पंक्ति में बदलकर चलाया जाता है।"""
import ast
import os
import re
import sys

अक्षर = r"A-Za-z_\u0900-\u0963\u0970-\u097F"
टोकन = re.compile(
    rf'\s+|#.*|[।॥]|(?P<पाठ>"[^"]*")|(?P<संख्या>\d+(?:\.\d+)?)'
    rf'|(?P<नाम>[{अक्षर}][{अक्षर}\d]*)|(?P<चिह्न>==|!=|<=|>=|[-+*/%=<>(),\[\]])'
)
शब्द = {"और": "and", "या": "or", "नहीं": "not", "सच": "True", "झूठ": "False"}


class बीजगलती(Exception):
    pass


def तोड़ो(पंक्ति, क्रम):
    जगह, सूची = 0, []
    पंक्ति = पंक्ति.replace("\u200c", "").replace("\u200d", "")
    while जगह < len(पंक्ति):
        म = टोकन.match(पंक्ति, जगह)
        if not म:
            raise बीजगलती(f"पंक्ति {क्रम}: यह चिह्न समझ नहीं आया: {पंक्ति[जगह]}")
        if म.lastgroup:
            सूची.append((म.lastgroup, म.group()))
        जगह = म.end()
    return सूची


def भाव(टोकन_सूची):
    भाग = []
    for किस्म, मूल in टोकन_सूची:
        if किस्म == "नाम":
            भाग.append(शब्द.get(मूल, "ब_" + मूल))
        elif किस्म == "संख्या":
            भाग.append(repr(float(मूल) if "." in मूल else int(मूल)))
        elif किस्म == "पाठ":
            भाग.append(repr(मूल[1:-1]))
        else:
            भाग.append(मूल)
    return " ".join(भाग)


def अनुवाद(स्रोत):
    बाहर, ढेर = [], []  # ढेर: [किस तरह का खंड, खाली है या नहीं]
    for क्रम, पंक्ति in enumerate(स्रोत.lstrip("\ufeff").split("\n"), 1):
        ट = तोड़ो(पंक्ति, क्रम)
        if not ट:
            बाहर.append("")
            continue
        मूल = [म for _, म in ट]
        पहला, आखिरी = मूल[0], मूल[-1]
        गहराई = len(ढेर)

        def चाहिए(शर्त, संदेश):
            if not शर्त:
                raise बीजगलती(f"पंक्ति {क्रम}: {संदेश}")

        if पहला in ("बस", "वरना"):
            चाहिए(ढेर, f"'{पहला}' से पहले कोई खंड शुरू नहीं हुआ")
            किस्म, खाली = ढेर.pop()
            भराव = "    " * गहराई + "pass" if खाली else ""
            if पहला == "बस":
                चाहिए(len(ट) == 1, "'बस' अकेला लिखें")
                बाहर.append(भराव)
                continue
            चाहिए(किस्म == "अगर", "'वरना' सिर्फ़ 'अगर' के साथ आता है")
            आगे = "    " * (गहराई - 1)
            पहले = "pass\n" if खाली else ""
            if पहले:  # पंक्ति-क्रम न बिगड़े
                बाहर[-1] += ("    " * गहराई) + "pass"
            if len(ट) == 1:
                बाहर.append(आगे + "else:")
                ढेर.append(["वरना", True])
            else:
                चाहिए(मूल[1] == "अगर" and आखिरी == "तो", "ऐसे लिखें: वरना अगर ... तो")
                बाहर.append(आगे + f"elif {भाव(ट[2:-1])}:")
                ढेर.append(["अगर", True])
            continue

        खंड = None
        if पहला == "अगर":
            चाहिए(आखिरी == "तो", "'अगर' की पंक्ति के अंत में 'तो' लिखें")
            कोड, खंड = f"if {भाव(ट[1:-1])}:", "अगर"
        elif पहला == "जबतक":
            चाहिए(आखिरी == "करो", "'जबतक' के अंत में 'करो' लिखें")
            कोड, खंड = f"while {भाव(ट[1:-1])}:", "जबतक"
        elif पहला == "हर":
            चाहिए(len(ट) > 4 and मूल[2] == "में" and आखिरी == "करो", "ऐसे लिखें: हर चीज़ में सूची करो")
            कोड, खंड = f"for {भाव(ट[1:2])} in {भाव(ट[3:-1])}:", "हर"
        elif पहला == "काम":
            कोड, खंड = f"def {भाव(ट[1:])}:", "काम"
        elif पहला == "लौटाओ":
            कोड = f"return {भाव(ट[1:])}"
        elif पहला == "दिखाओ":
            कोड = f"ब_दिखाओ({भाव(ट[1:])})"
        elif पहला == "जोड़ो":
            कोड = f"ब_जोड़ो({भाव(ट[1:])})"
        elif पहला == "मान":
            कोड = भाव(ट[1:])
        else:
            कोड = भाव(ट)
        बाहर.append("    " * गहराई + कोड)
        if ढेर:
            ढेर[-1][1] = False
        if खंड:
            ढेर.append([खंड, True])
    if ढेर:
        raise बीजगलती(f"'{ढेर[-1][0]}' वाले खंड के बाद 'बस' लिखना भूल गए")
    return "\n".join(बाहर)


def पाठ(मान):
    if isinstance(मान, bool):
        return "सच" if मान else "झूठ"
    if isinstance(मान, float) and मान.is_integer():
        return str(int(मान))
    if isinstance(मान, list):
        return "[" + ", ".join(पाठ(x) for x in मान) + "]"
    return str(मान)


def जमा(क, ख):
    if isinstance(क, str) or isinstance(ख, str):
        return पाठ(क) + पाठ(ख)
    return क + ख


class जोड़_बदलो(ast.NodeTransformer):
    def visit_BinOp(self, node):
        self.generic_visit(node)
        if not isinstance(node.op, ast.Add):
            return node
        नया = ast.Call(ast.Name("_जमा", ast.Load()), [node.left, node.right], [])
        return ast.copy_location(नया, node)


def संख्या(मान):
    try:
        न = float(मान)
    except (ValueError, TypeError):
        raise बीजगलती(f"यह संख्या नहीं है: {मान}")
    return int(न) if न.is_integer() else न


def माहौल(फ़ोल्डर):
    env = {"_जमा": जमा}

    def जोड़ो(नाम):
        रास्ता = os.path.join(फ़ोल्डर, नाम)
        with open(रास्ता, encoding="utf-8-sig") as f:
            स्रोत = f.read()
        if नाम.endswith(".py"):  # Python में लिखी पुस्तकालय
            अलग = {}
            exec(compile(स्रोत, रास्ता, "exec"), अलग)
            for k, v in अलग["काम_सूची"].items():
                env["ब_" + k] = v
        else:
            चलाओ(स्रोत, env, रास्ता)

    बने_बनाए = {
        "दिखाओ": lambda *a: print(*[पाठ(x) for x in a]),
        "पूछो": lambda सवाल="": input(सवाल),
        "संख्या": संख्या,
        "लंबाई": len,
        "डालो": lambda सूची, चीज़: सूची.append(चीज़),
        "गिनती": lambda से, तक: list(range(से, तक + 1)),
        "जोड़ो": जोड़ो,
    }
    env.update({"ब_" + k: v for k, v in बने_बनाए.items()})
    return env


def चलाओ(स्रोत, env, नाम="<बीज>"):
    try:
        पेड़ = ast.parse(अनुवाद(स्रोत), नाम)
    except SyntaxError as ग:
        raise बीजगलती(f"पंक्ति {ग.lineno}: लिखने का तरीका गलत है")
    पेड़ = ast.fix_missing_locations(जोड़_बदलो().visit(पेड़))
    exec(compile(पेड़, नाम, "exec"), env)


def main():
    for धारा in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(धारा, "reconfigure"):
            धारा.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        print("इस्तेमाल: python बीज.py फ़ाइल.बीज")
        return 1
    रास्ता = sys.argv[1]
    try:
        with open(रास्ता, encoding="utf-8-sig") as f:
            स्रोत = f.read()
        चलाओ(स्रोत, माहौल(os.path.dirname(os.path.abspath(रास्ता))), रास्ता)
    except बीजगलती as ग:
        print("गलती:", ग)
    except NameError as ग:
        म = re.search(r"'ब_(.+?)'", str(ग))
        print("गलती: यह नाम पहले नहीं बनाया:", म.group(1) if म else ग)
    except ZeroDivisionError:
        print("गलती: शून्य से भाग नहीं होता")
    except FileNotFoundError as ग:
        print("गलती: फ़ाइल नहीं मिली:", ग.filename)
    except Exception as ग:
        print("गलती: प्रोग्राम रुक गया:", ग)
    else:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
