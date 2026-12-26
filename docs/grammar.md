# Fuji's grammar

To learn or look something up, use the [reference](reference.md): every example there is tested.
This page is for people who want to write a tool for Fuji (an editor, a formatter, a syntax
highlighter). What changed from one version to the next is in the [CHANGELOG](../CHANGELOG.md).

## Type names (what `type()` returns)

| Value | `type()` |
|---|---|
| `1`, `1.5`, `"a"`, `true`, `null` | `int`, `float`, `str`, `bool`, `null` |
| `[1]`, `{"a": 1}`, `(1, 2)` | `List`, `Dict`, `Tuple` |
| `Ok(1)`, `Err("x")` | `Ok`, `Err` |
| function, lambda, module function, method | `fn` |
| instance of `type Point { ... }` | `Point` |
| `slice(1, 3)` | `Slice` |
| `5 m` | `Measure` |

The rule: **lowercase** is a name you write in a type annotation (`int`, `float`, `str`, `bool`,
`null`, `fn`); **uppercase** is a compound type or one that somebody created (`List`, `Dict`,
`Tuple`, `Result`, `Ok`, `Err` and your own `type`). No Python name (`NoneType`, `dict_keys`...)
shows up for people who program in Fuji: `tests/test_no_python_showing.py` checks this.

## Grammar (simplified EBNF)

```ebnf
program      ::= statement*

statement    ::= decorator* (let_stmt | fn_decl | type_decl | extends_decl | pub_decl
               | if_stmt | for_stmt | while_stmt | loop_stmt | return_stmt | "break" | "continue"
               | match_stmt | import_stmt | test_block
               | with_stmt | try_stmt
               | assignment | expr_stmt)

let_stmt     ::= "let" ["immut"] IDENT [":" type] "=" expr
fn_decl      ::= ["async"] "fn" IDENT "(" params? ")" ["->" type] block
decorator    ::= "@" expr
pub_decl     ::= "pub" (fn_decl | type_decl | let_stmt)
type_decl    ::= "type" IDENT "{" field* "}"
extends_decl ::= "type" IDENT "extends" path "{" (let_stmt | fn_decl)* "}"
if_stmt      ::= "if" expr block ["else" (if_stmt | block)]
for_stmt     ::= "for" IDENT ("," IDENT)* "in" expr block   // for key, value in d
while_stmt   ::= "while" expr block
loop_stmt    ::= "loop" block                               // until a break
assignment   ::= postfix "=" (assignment | expr)            // x = 1, items[0] = 1, p.x = 1
return_stmt  ::= "return" expr?
match_stmt   ::= "match" expr "{" arm* "}"
arm          ::= pattern ("|" pattern)* ["if" expr] "->" (assignment | expr | return_stmt | block)
pattern      ::= expr | list_pattern | tuple_pattern
list_pattern ::= "[" [pattern ("," pattern)* [","]] [".." IDENT] "]"
tuple_pattern ::= "(" [pattern ("," pattern)+ [","]] ")"
import_stmt  ::= "import" (path ["as" IDENT] | STRING "as" IDENT)
with_stmt    ::= "with" expr ["as" IDENT] block
try_stmt     ::= "try" block "catch" IDENT block
test_block   ::= "test" STRING block
expr_stmt    ::= expr

block        ::= "{" statement* "}"
params       ::= param ("," param)*
param        ::= IDENT [":" type] ["=" expr]
field        ::= IDENT ":" type
path         ::= IDENT ("." IDENT)*

type         ::= base_type "?"?
base_type    ::= "int" | "float" | "str" | "bool" | "any" | "fn"
               | "[" type "]"
               | "{" type ":" type "}"
               | "Result" "<" type "," type ">"
               | IDENT

expr         ::= null_coal
null_coal    ::= or_expr ("??" (or_expr | return_stmt))*
or_expr      ::= and_expr ("or" and_expr)*
and_expr     ::= not_expr ("and" not_expr)*
not_expr     ::= "not" not_expr | equality                  // not x == 3 is not (x == 3)
equality     ::= compare (("=="|"!=") compare)*
compare      ::= add (("<"|">"|"<="|">="|"in") add)*
add          ::= mul (("+"|"-") mul)*
mul          ::= unary (("*"|"/"|"%"|"div") unary)*
unary        ::= ("-" | "await") unary | postfix
postfix      ::= primary (call | index | member | "?")*
call         ::= "(" (arg ("," arg)*)? ")"
arg          ::= expr | IDENT "=" expr
index        ::= "[" (slice | expr) "]"
slice        ::= [expr] ":" [expr] [":" [expr]]
member       ::= ("." | "?.") IDENT
primary      ::= INT | FLOAT | STRING | BOOL | NULL | unit_literal
               | IDENT | "[" args? "]" | "(" expr ")"
               | tuple_literal | dict_literal
               | lambda_expr
tuple_literal ::= "(" [expr ("," expr)+ [","]] ")"
               | "(" expr "," ")"
               | "(" ")"
dict_literal ::= "{" [dict_entry ("," dict_entry)* [","]] "}"
dict_entry   ::= expr ":" expr
lambda_expr  ::= "|" params? "|" (expr | block)
unit_literal ::= ["-"] (INT | FLOAT) UNIT          // 5 m, -40 C, 80 km/h

// STRING: "{expr}" inside the text becomes the value of the calculation;
// {{ e }} (or \{ e \}) write a real brace. Inside the braces comments (//)
// and Python formats ({x:.2f}) don't work.
```

## Special operators

| Operator | Use |
|---|---|
| `->` | Return type of a function, and the arm of a `match` |
| `?.` | Reads a member, or gives `null` if the left side is `null` |
| `??` | Uses the right side when the left side is `null` |
| `?` in a type | The value can be `null` (`str?`) |
| `?` after an expression | Returns the `Err` right away; with `Ok`, carries on with the value |
| `div` | Whole-number division |

## Reserved words

`as` `fn` `let` `immut` `type` `import` `pub` `impl` `extends` `interface` `if` `else` `for`
`while` `loop` `match` `return` `break` `continue` `async` `await` `true` `false` `null` `and`
`or` `not` `in` `div` `Result` `Ok` `Err` `test` `with` `try` `catch`
