// Fixed MiniC interpreter for a tiny Java-like stack machine.

let ip = 0;
let running = 1;
let op = 0;
let arg = 0;
let a = 0;
let b = 0;

while (running) {
  op = get(program_ops, ip);
  arg = get(program_args, ip);

  if (op == 0) {
    running = 0;
  } else {
    if (op == 1) {
      push(stack, arg);
      ip = ip + 1;
    } else {
      if (op == 2) {
        push(stack, get(locals, arg));
        ip = ip + 1;
      } else {
        if (op == 3) {
          a = pop(stack);
          set(locals, arg, a);
          ip = ip + 1;
        } else {
          if (op == 4) {
            b = pop(stack);
            a = pop(stack);
            push(stack, a + b);
            ip = ip + 1;
          } else {
            if (op == 5) {
              b = pop(stack);
              a = pop(stack);
              push(stack, a - b);
              ip = ip + 1;
            } else {
              if (op == 6) {
                b = pop(stack);
                a = pop(stack);
                push(stack, a * b);
                ip = ip + 1;
              } else {
                if (op == 7) {
                  b = pop(stack);
                  a = pop(stack);
                  push(stack, a / b);
                  ip = ip + 1;
                } else {
                  if (op == 8) {
                    a = pop(stack);
                    print(a);
                    ip = ip + 1;
                  } else {
                    if (op == 9) {
                      ip = arg;
                    } else {
                      if (op == 10) {
                        b = pop(stack);
                        a = pop(stack);
                        if (a > b) {
                          ip = arg;
                        } else {
                          ip = ip + 1;
                        }
                      } else {
                        if (op == 11) {
                          b = pop(stack);
                          a = pop(stack);
                          if (a <= b) {
                            ip = arg;
                          } else {
                            ip = ip + 1;
                          }
                        } else {
                          if (op == 12) {
                            push(stack, read_int());
                            ip = ip + 1;
                          } else {
                            running = 0;
                          }
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
