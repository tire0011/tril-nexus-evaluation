"""Phase 5 probe — confirm candidate procedure ASTs can be injected into the native
formal VM's memory (mem[name]={params,ast}) and executed/verified by the native VM.
This de-risks the induction-adapter approach before building the full experiment."""
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent / 'repo' / 'tril-nexus'
sys.path.insert(0, str(REPO))
import nexus015g as G  # noqa: E402


def run_proc(mem, name, x):
    return G.VM(mem, G.Selector(), 100000, 10).run(('call', name, [('num', x)]))[0]


def t_const(c):
    return ('num', c)

def t_id():
    return ('var', 'a')

def t_succ():
    return ('call', 'S', [('var', 'a')])

def t_add(c):  # n + c  ==  c nested S around a
    ast = ('var', 'a')
    for _ in range(c):
        ast = ('call', 'S', [ast])
    return ast

def t_double():  # 2n, recursive via match
    return ('match', [('var', 'a')], [
        ([('num', 0)], ('num', 0)),
        ([('succ', ('bind', 'k'))],
         ('call', 'S', [('call', 'S', [('call', 'double', [('var', 'k')])])])),
    ])

def t_mul(c):  # c*n, recursive: mul_c(a)=match a with O=>O | S k => add_c(mul_c k)
    # add_c(x) = x + c via c nested S; here inline: S^c (mul_c k)
    def addc(ast):
        for _ in range(c):
            ast = ('call', 'S', [ast])
        return ast
    return ('match', [('var', 'a')], [
        ([('num', 0)], ('num', 0)),
        ([('succ', ('bind', 'k'))], addc(('call', 'mul%d' % c, [('var', 'k')]))),
    ])


def main():
    mem = {}
    cands = {
        'const2': (['a'], t_const(2)),
        'id': (['a'], t_id()),
        'succ': (['a'], t_succ()),
        'add2': (['a'], t_add(2)),
        'double': (['a'], t_double()),
        'mul3': (['a'], t_mul(3)),
    }
    for name, (params, ast) in cands.items():
        mem[name] = {'params': params, 'ast': ast, 'dependencies': [],
                     'source_sha256': 'probe', 'definition_sha256': 'probe'}
    tests = [('const2', 5, 2), ('id', 5, 5), ('succ', 5, 6), ('add2', 5, 7),
             ('double', 5, 10), ('double', 0, 0), ('mul3', 4, 12), ('mul3', 0, 0)]
    print('=== native VM execution of injected candidate ASTs ===')
    allok = True
    for name, x, exp in tests:
        try:
            got = run_proc(mem, name, x)
        except Exception as e:
            got = f'ERR {e}'
        ok = (got == exp)
        allok &= ok
        print(f'  {name}({x}) = {got}  expected {exp}  {"OK" if ok else "FAIL"}')
    print('ALL OK' if allok else 'SOME FAILED')

    # negative control: unknown procedure must abstain (Missing), not fabricate
    try:
        run_proc(mem, 'nonexistent', 3)
        print('  negative control: NO ERROR (BAD)')
    except G.Missing as e:
        print(f'  negative control: Missing (OK) -> {e}')


if __name__ == '__main__':
    main()
