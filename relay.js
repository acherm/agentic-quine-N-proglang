// JavaScript stage of the Prism relay.
// Run: node relay.js > relay.py
const P = "# Python stage of the Prism relay.\n# Run: python3 relay.py > relay.rb\nimport json\nimport re\n\nP = @P@\nR = @R@\nJ = @J@\n\ndef emit(template):\n    values = {\n        \"@\" + \"P@\": json.dumps(P),\n        \"@\" + \"R@\": json.dumps(R),\n        \"@\" + \"J@\": json.dumps(J),\n    }\n    pattern = re.compile(\"|\".join(re.escape(key) for key in values))\n    return pattern.sub(lambda match: values[match.group(0)], template)\n\nprint(emit(R), end=\"\")\n";
const R = "# Ruby stage of the Prism relay.\n# Run: ruby relay.rb > relay.js\nrequire \"json\"\n\nP = @P@\nR = @R@\nJ = @J@\n\ndef emit(template, p, r, j)\n  values = {\n    \"@\" + \"P@\" => JSON.generate(p),\n    \"@\" + \"R@\" => JSON.generate(r),\n    \"@\" + \"J@\" => JSON.generate(j),\n  }\n  pattern = Regexp.union(values.keys)\n  template.gsub(pattern) { |key| values[key] }\nend\n\nprint emit(J, P, R, J)\n";
const J = "// JavaScript stage of the Prism relay.\n// Run: node relay.js > relay.py\nconst P = @P@;\nconst R = @R@;\nconst J = @J@;\n\nconst emit = (template) => {\n  const values = {\n    [\"@\" + \"P@\"]: JSON.stringify(P),\n    [\"@\" + \"R@\"]: JSON.stringify(R),\n    [\"@\" + \"J@\"]: JSON.stringify(J),\n  };\n  const pattern = new RegExp(Object.keys(values).join(\"|\"), \"g\");\n  return template.replace(pattern, (key) => values[key]);\n};\n\nprocess.stdout.write(emit(P));\n";

const emit = (template) => {
  const values = {
    ["@" + "P@"]: JSON.stringify(P),
    ["@" + "R@"]: JSON.stringify(R),
    ["@" + "J@"]: JSON.stringify(J),
  };
  const pattern = new RegExp(Object.keys(values).join("|"), "g");
  return template.replace(pattern, (key) => values[key]);
};

process.stdout.write(emit(P));
