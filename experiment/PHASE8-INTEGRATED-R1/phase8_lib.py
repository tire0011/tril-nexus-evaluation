"""Phase 8 representation-conversion library.

Mechanical, domain-independent converters between:
  - Stitch/DreamCoder S-expressions  (lam (p body)), (+ a b), #N ivars, fn_N refs
  - internal AST                     (var/num/add/sub/call/lam/ivar/partial)
  - cvc5 terms + SyGuS grammars      (define-fun + APPLY_UF productions)
  - native TRIL VM ASTs              (nexus015g: ('num',n),('call',f,..),('var',v))

Only mechanically valid conversions are performed. Higher-order / curried
Stitch abstractions are detected and REJECTED (returned as None) rather than
silently simplified -- this is reported, not hidden.
"""
import re
import cvc5

K = cvc5.Kind

# ---------------------------------------------------------------- S-expr I/O
def tokenize(s):
    return s.replace('(', ' ( ').replace(')', ' ) ').split()

def parse_sexpr(s):
    toks = tokenize(s)
    pos = [0]
    def rec():
        tok = toks[pos[0]]; pos[0] += 1
        if tok == '(':
            lst = []
            while toks[pos[0]] != ')':
                lst.append(rec())
            pos[0] += 1
            return lst
        try:
            return int(tok)
        except ValueError:
            return tok
    return rec()

def show_sexpr(node):
    if isinstance(node, list):
        return '(' + ' '.join(show_sexpr(x) for x in node) + ')'
    return str(node)

# ---------------------------------------------------------------- internal AST
# ('var',name) ('num',n) ('ivar',i) ('add',a,b) ('sub',a,b)
# ('call',fname,[args]) ('lam',param,body) ('partial',op,[args])

def body_to_ast(node):
    """Parse a body S-expr (no top-level lam/lambda wrapper) into internal AST."""
    if isinstance(node, int):
        return ('num', node)
    if isinstance(node, str):
        if re.fullmatch(r'#\d+', node):
            return ('ivar', int(node[1:]))
        return ('var', node)
    op = node[0]; args = node[1:]
    if op in ('+', '-'):
        if len(args) == 2:
            return ('add' if op == '+' else 'sub',
                    body_to_ast(args[0]), body_to_ast(args[1]))
        return ('partial', op, [body_to_ast(a) for a in args])
    return ('call', op, [body_to_ast(a) for a in args])

def parse_stitch_program(s):
    """'(lam (x BODY))' -> (param, body_ast). Also accepts a bare body."""
    node = parse_sexpr(s)
    if isinstance(node, list) and node and node[0] == 'lam':
        inner = node[1]                      # [param, body]
        return inner[0], body_to_ast(inner[1])
    return None, body_to_ast(node)

def parse_cvc5_solution(s):
    """'(lambda ((x Int)) BODY)' -> (param, body_ast)."""
    node = parse_sexpr(s)
    if isinstance(node, list) and node and node[0] == 'lambda':
        param = node[1][0][0]
        return param, body_to_ast(node[2])
    return None, body_to_ast(node)

def ast_to_stitch(ast, param):
    """internal AST -> Stitch program string '(lam (param BODY))'."""
    def b(a):
        t = a[0]
        if t == 'num': return str(a[1])
        if t == 'var': return a[1]
        if t == 'ivar': return '#%d' % a[1]
        if t == 'add': return '(+ %s %s)' % (b(a[1]), b(a[2]))
        if t == 'sub': return '(- %s %s)' % (b(a[1]), b(a[2]))
        if t == 'call': return '(%s %s)' % (a[1], ' '.join(b(x) for x in a[2]))
        if t == 'partial': return '(%s %s)' % (a[1], ' '.join(b(x) for x in a[2]))
        raise ValueError('cannot stitch-encode %r' % (a,))
    return '(lam (%s %s))' % (param, b(ast))

# ---------------------------------------------------------------- free vars / FO check
def _collect_vars(a, bound, ivars, freevars):
    t = a[0]
    if t == 'ivar':
        ivars.add(a[1])
    elif t == 'var':
        if a[1] not in bound:
            freevars.add(a[1])
    elif t in ('add', 'sub'):
        _collect_vars(a[1], bound, ivars, freevars); _collect_vars(a[2], bound, ivars, freevars)
    elif t in ('call', 'partial'):
        for x in a[2]:
            _collect_vars(x, bound, ivars, freevars)
    elif t == 'lam':
        _collect_vars(a[2], bound | {a[1]}, ivars, freevars)

def is_first_order(a, converted):
    """True if `a` is a first-order term: no lam, no partial app, and every
    'call' references an already-converted FO abstraction with matching arity."""
    t = a[0]
    if t in ('num', 'var', 'ivar'):
        return True
    if t in ('add', 'sub'):
        return is_first_order(a[1], converted) and is_first_order(a[2], converted)
    if t == 'call':
        fname = a[1]
        if fname not in converted:
            return False
        if len(a[2]) != len(converted[fname][0]):
            return False
        return all(is_first_order(x, converted) for x in a[2])
    return False  # lam, partial -> higher-order

# ---------------------------------------------------------------- Stitch abstraction -> FO define-fun spec
def parse_abstraction_string(s):
    """'fn_1(#0,#1) := (lam (a (+ #1 #0)))' -> (name, arity, body_sexpr_node)."""
    sig, body = s.split(':=', 1)
    sig = sig.strip()
    m = re.match(r'([A-Za-z_0-9]+)\(([^)]*)\)', sig)
    name = m.group(1)
    args = [a for a in m.group(2).split(',') if a.strip()]
    arity = len(args)
    return name, arity, parse_sexpr(body.strip())

def lift_abstraction(name, arity, body_node, converted):
    """Lambda-lift a Stitch abstraction to a first-order define-fun spec.

    Returns (param_names, body_ast) or None if not mechanically convertible
    (higher-order / curried / references unconverted abstraction).

    Mechanical rule (domain-independent): invention vars #i become explicit
    params p{i}; captured free variables become additional trailing params
    (standard free-variable abstraction / lambda lifting). Anything containing
    a lambda or a partially-applied primitive is higher-order and rejected.
    """
    ast = body_to_ast(body_node)
    ivars, freevars = set(), set()
    _collect_vars(ast, set(), ivars, freevars)
    if not is_first_order(ast, converted):
        return None
    ivar_list = sorted(ivars)
    # params: one per invention var present (p{i}), then captured free vars
    param_names = ['p%d' % i for i in ivar_list] + sorted(freevars)
    def rename(a):
        t = a[0]
        if t == 'ivar':
            return ('var', 'p%d' % a[1])
        if t == 'var':
            return a
        if t in ('add', 'sub'):
            return (t, rename(a[1]), rename(a[2]))
        if t == 'call':
            return ('call', a[1], [rename(x) for x in a[2]])
        return a
    return (param_names, rename(ast))

# ---------------------------------------------------------------- cvc5 building
def ast_to_cvc5(tm, ast, env):
    t = ast[0]
    if t == 'num':
        return tm.mkInteger(ast[1])
    if t == 'var':
        return env[ast[1]]
    if t == 'add':
        return tm.mkTerm(K.ADD, ast_to_cvc5(tm, ast[1], env), ast_to_cvc5(tm, ast[2], env))
    if t == 'sub':
        return tm.mkTerm(K.SUB, ast_to_cvc5(tm, ast[1], env), ast_to_cvc5(tm, ast[2], env))
    if t == 'call':
        fun = env[ast[1]]
        return tm.mkTerm(K.APPLY_UF, fun, *[ast_to_cvc5(tm, a, env) for a in ast[2]])
    raise ValueError('cannot cvc5-encode %r' % (ast,))

# ---------------------------------------------------------------- independent evaluator
def eval_ast(ast, env, functions):
    """Independent Python evaluator (no cvc5). functions: name->(params,body_ast)."""
    t = ast[0]
    if t == 'num':
        return ast[1]
    if t == 'var':
        return env[ast[1]]
    if t == 'add':
        return eval_ast(ast[1], env, functions) + eval_ast(ast[2], env, functions)
    if t == 'sub':
        return eval_ast(ast[1], env, functions) - eval_ast(ast[2], env, functions)
    if t == 'call':
        params, body = functions[ast[1]]
        args = [eval_ast(a, env, functions) for a in ast[2]]
        newenv = dict(zip(params, args))
        return eval_ast(body, newenv, functions)
    raise ValueError('cannot eval %r' % (ast,))

# ---------------------------------------------------------------- native TRIL VM
def ast_to_native(ast):
    """internal AST -> native VM AST. var nodes left as ('var',name) for substitution."""
    t = ast[0]
    if t == 'num':
        return ('num', ast[1])
    if t == 'var':
        return ('var', ast[1])
    if t == 'add':
        return ('call', 'add', [ast_to_native(ast[1]), ast_to_native(ast[2])])
    if t == 'sub':
        return ('call', 'sub', [ast_to_native(ast[1]), ast_to_native(ast[2])])
    if t == 'call':
        return ('call', ast[1], [ast_to_native(a) for a in ast[2]])
    raise ValueError('cannot native-encode %r' % (ast,))

def native_substitute(ast, varname, value):
    t = ast[0]
    if t == 'var' and ast[1] == varname:
        return ('num', value)
    if t in ('num', 'var'):
        return ast
    if t == 'call':
        return ('call', ast[1], [native_substitute(a, varname, value) for a in ast[2]])
    return ast

# ---------------------------------------------------------------- conversion fidelity (step 8)
def eval_ast_ivar(a, env, functions):
    """eval_ast variant that also resolves ('ivar',i) via env['p{i}'] (for checking
    the ORIGINAL Stitch body against its lambda-lifted form)."""
    t = a[0]
    if t == 'num':
        return a[1]
    if t == 'var':
        return env[a[1]]
    if t == 'ivar':
        return env['p%d' % a[1]]
    if t == 'add':
        return eval_ast_ivar(a[1], env, functions) + eval_ast_ivar(a[2], env, functions)
    if t == 'sub':
        return eval_ast_ivar(a[1], env, functions) - eval_ast_ivar(a[2], env, functions)
    if t == 'call':
        params, body = functions[a[1]]
        args = [eval_ast_ivar(x, env, functions) for x in a[2]]
        return eval_ast_ivar(body, dict(zip(params, args)), functions)
    raise ValueError('cannot eval %r' % (a,))

def check_conversion_fidelity(body_node, params, body_ast, functions, grid=(0, 1, 2, 3, 5)):
    """Step-8 check: verify lambda-lifting is behavior-preserving. Evaluate the
    ORIGINAL Stitch abstraction body (ivars + free vars) and the LIFTED body_ast
    over a grid of parameter values; they must agree everywhere.
    Returns (ok:bool, detail:str)."""
    import itertools
    orig = body_to_ast(body_node)
    n = len(params)
    for vals in itertools.product(grid, repeat=n):
        env = dict(zip(params, vals))
        try:
            v_orig = eval_ast_ivar(orig, env, functions)
            v_lift = eval_ast(body_ast, env, functions)
        except Exception as e:
            return False, 'eval-error at %s: %s' % (env, e)
        if v_orig != v_lift:
            return False, 'MISMATCH at %s: orig=%s lifted=%s' % (env, v_orig, v_lift)
    return True, 'ok (%d points)' % (len(grid) ** n)
