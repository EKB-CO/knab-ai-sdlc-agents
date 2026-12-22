"""Random sessions for `deep_test.py fuzz`.

Copy to oracle/fuzz_gen.py of the slice and adapt RESOURCES, body() and next() to the endpoints in inventory.json.
This example is for a shop API with stores, products, buyers and purchases. Cover every endpoint, and keep most
requests valid: a session that only collects errors never reaches the business rules.
"""
import json
import random

# Values that JavaScript, .NET and Java tend to treat differently.
STRINGS = ["Pen", "Café", "日本", "😀 shop", " padded ", 'a"b\\c', "<b>&'", "x" * 300, "0", "null", "tab\there"]
BLANKS = ["", "  ", "\t\n", " ", "　", "﻿", " ", "​", "\u0085", "\x1c"]
NUMBERS = ["0", "1", "2", "3", "10", "99", "1000", "1.0", "1e2", "-0", "9007199254740991"]
BAD_NUMBERS = ["-1", "1.5", "1e-1", '"3"', "null", "true", "[]", "{}", '""', '" 4 "', "[3]", "1e400"]
BAD_STRINGS = ["null", "true", "[]", "{}", '["a"]', "5", "1.5"]
BAD_BODIES = ["{bad", '{"name":"a",}', "[1]", "[]", '"str"', "null", "12", "{}", "", "   ", '{"a":01}', '{"a":NaN}',
              "﻿{}", '{"a":.5}', "// c\n{}"]
BAD_IDS = ["999", "0", "-1", "abc", "1.5", "01", "1e0", "+1", "%201", "%31", "0x1", "null", "NaN",
           "99999999999999999999"]
EMAILS = ["u", "Straße", "Éric", "İx", "ΟΣ", "K", "k"]
TYPES = [None, "text/plain", "application/json; charset=utf-8", "APPLICATION/JSON", "application/vnd.api+json"]

RESOURCES = ["stores", "products", "buyers", "purchases"]
NESTED = {"stores": "products", "buyers": "purchases"}


def known_deviation(request, source, target):
    """Return the id of an accepted difference in decisions.md that explains this difference, or None.

    Test for exactly that deviation, so that other differences are still found.
    source and target are {"status", "headers", "body"}.
    """
    return None


class Generator:
    def __init__(self, seed):
        self.r = random.Random(seed)  # the only source of randomness, so that a seed can be repeated
        self.ids = {name: [] for name in RESOURCES}
        self.deleted = {name: [] for name in RESOURCES}
        self.emails = ["ann@x.com"]

    def chance(self, p):
        return self.r.random() < p

    def string(self):
        if self.chance(0.05):
            return self.r.choice(BAD_STRINGS)
        return json.dumps(self.r.choice(BLANKS if self.chance(0.05) else STRINGS), ensure_ascii=self.chance(0.5))

    def number(self):
        return self.r.choice(BAD_NUMBERS if self.chance(0.1) else NUMBERS)

    def email(self):
        if self.chance(0.5):
            self.emails.append(f"{self.r.choice(EMAILS)}{self.r.randrange(400)}@x.com")
            return json.dumps(self.emails[-1])
        return json.dumps(self.r.choice([str.upper, str.lower, str.swapcase])(self.r.choice(self.emails)))

    def ref(self, name):
        """An id for a body: mostly existing, sometimes deleted or invalid."""
        if self.ids[name] and self.chance(0.9):
            return str(self.r.choice(self.ids[name]))
        return str(self.r.choice(self.deleted[name] or [999])) if self.chance(0.5) else self.r.choice(BAD_NUMBERS)

    def path_id(self, name):
        return self.r.choice(BAD_IDS) if self.chance(0.08) else self.ref(name).strip('"[]{} ') or "1"

    def body(self, name):
        if self.chance(0.04):
            return self.r.choice(BAD_BODIES)
        fields = {
            "stores": lambda: [("name", self.string()), ("location", self.string())],
            "products": lambda: [("storeId", self.ref("stores")), ("name", self.string()),
                                 ("priceCents", self.number()), ("stock", self.number())],
            "buyers": lambda: [("name", self.string()), ("email", self.email()), ("balanceCents", self.number())],
            "purchases": lambda: [("buyerId", self.ref("buyers")), ("productId", self.ref("products")),
                                  ("quantity", self.r.choice(["1", "2", "3"]) if self.chance(0.8) else self.number())],
        }[name]()
        fields = [f for f in fields if not self.chance(0.04)]
        if self.chance(0.1):
            fields.append((self.r.choice(["id", "extra", "__proto__", "constructor"]), "77"))
        if self.chance(0.3):
            self.r.shuffle(fields)
        return "{" + ",".join(f"{json.dumps(k)}:{v}" for k, v in fields) + "}"

    def next(self):
        """Return (method, path, body bytes or None, content type or None)."""
        name = self.r.choice(RESOURCES)
        path, body = f"/{name}", None
        method = self.r.choices(["POST", "PUT", "DELETE", "GET"], [45, 13, 9, 33])[0]
        if method in ("PUT", "DELETE") or method == "GET" and self.chance(0.7):
            path += "/" + self.path_id(name).replace(" ", "%20")
            if method == "GET" and name in NESTED and self.chance(0.4):
                path += "/" + NESTED[name]
        if method in ("POST", "PUT"):
            body = self.body(name)
        if self.chance(0.02):
            path = self.r.choice([path + "/", path.upper(), path + "?a=1&b=2", path + "/zzz"])
        ctype = None
        if body is not None:
            ctype = self.r.choice(TYPES) if self.chance(0.04) else "application/json"
        return method, path, None if body is None else body.encode(), ctype

    def learn(self, request, status, body):
        """Called after each request with the source's answer."""
        method, path = request[:2]
        parts = path.lower().split("?")[0].strip("/").split("/")
        if method == "POST" and status == 201:
            self.ids[parts[0]].append(body["id"])
        if method == "DELETE" and status == 204:
            number = int(parts[1]) if parts[1].isdigit() else None
            if number in self.ids[parts[0]]:
                self.ids[parts[0]].remove(number)
                self.deleted[parts[0]].append(number)
