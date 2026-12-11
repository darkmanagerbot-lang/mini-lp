import ast, operator
OPS={ast.Add:operator.add, ast.Sub:operator.sub, ast.Mult:operator.mul, ast.Div:operator.truediv, ast.Pow:operator.pow, ast.Mod:operator.mod, ast.USub:operator.neg, ast.UAdd:operator.pos}
def solve(expr):
    tree=ast.parse(expr, mode="eval")
    def walk(node):
        if isinstance(node, ast.Expression): return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value,(int,float)): return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            a,b=walk(node.left),walk(node.right)
            if abs(a)>1e100 or abs(b)>1e100: raise ValueError()
            return OPS[type(node.op)](a,b)
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS: return OPS[type(node.op)](walk(node.operand))
        raise ValueError("Допустимы только числа и арифметические операции.")
    result=walk(tree)
    if abs(result)>1e100: raise ValueError("Слишком большое число.")
    return result
