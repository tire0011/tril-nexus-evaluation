import stitch_core as sc
import json

# Corpus of arithmetic programs (stitch/DreamCoder S-expression format) with
# shared substructure: several programs reuse the "double" pattern (+ a a).
corpus = [
    "(lam (a (+ a a)))",                 # double
    "(lam (a (+ a (+ a a))))",           # triple = a + double
    "(lam (a (+ (+ a a) (+ a a))))",     # quad = double + double
    "(lam (a (+ a (+ a (+ a a)))))",     # 4a variant
    "(lam (a (+ (+ a a) a)))",           # 3a variant
]

print("corpus size:", len(corpus))
try:
    result = sc.compress(corpus, iterations=3, max_arity=2, threads=1, silent=True)
    print("=== CompressionResult type:", type(result).__name__)
    attrs = [a for a in dir(result) if not a.startswith('_')]
    print("=== attrs:", attrs)
    for attr in attrs:
        try:
            v = getattr(result, attr)
            if not callable(v):
                print("--- %s ---" % attr)
                print(repr(v)[:800])
        except Exception as e:
            print(attr, "err", e)
except Exception as e:
    import traceback; traceback.print_exc()
    print("COMPRESS ERROR:", type(e).__name__, e)
