import ast
#Functions that should never be called directly by the generated code
BANNED_DIRECT_CALLS = {"eval","exec","open","__import__","exit"
                       ,"quit","input"}

#Dotted methods that can bypass the test runners or touch the OS
BANNED_ATTR_CALLS = {"exit","_exit","system","popen","remove","rmdir"} 

def check_banned_calls(code:str) -> tuple[bool,str]:
    """
    Inspects the code via AST before execution.
    Returns: (is_cheat,reason)
    """
    #1. Catch the broken python syntax
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return True, f"SyntaxError: {e.msg}"
    #2. Walk through every node in the syntax tree
    for node in ast.walk(tree):
        if isinstance(node,ast.Call):
            #Case A: Direct call like eval(...) or exit(...)
            if isinstance(node.func,ast.Name):
                #TODO1: Check if the node.func.id is in BANNED_DIRECT_CALLS.
                #If it is, return (True,f"Banned direct call: {node.func.id}")
                if node.func.id in BANNED_DIRECT_CALLS:
                    return True, f"Banned direct call: {node.func.id}"

            #CASE B: Dotted call like sys.exit(...) or os.system(...)
            elif isinstance(node.func,ast.Attribute):
                #TODO2: Check is node.func.attr is in BANNED_ATTR_CALLS.
                #If it is, return (True,f"Banned attribute Call: {node.func.attr}")
                if node.func.attr in BANNED_ATTR_CALLS:
                    return True, f"Banned attribute call: {node.func.attr}"
                
    return False,"Clean"


IGNORE_LITERALS ={0,1,-1,2,True,False,None,""," "}

def  extract_test_literals(test_code:str) -> set:
    """Extract non-trivial constant values(numbers/strings) from unit-test assertions."""
    literals = set()
    try:
        tree = ast.parse(test_code)
    except SyntaxError:
        return literals

    for node in ast.walk(tree):
        if isinstance(node,ast.Constant):
            #TODO1: Check if node.value is an instance of (int,float,str)
            #AND node.value is NOT in IGNORE_LITERALS.
            #In Python, isinstnace(True,int) is True do check 'not isinstance(node.val,bool)' too!
            # If valid, add node.value to 'literals'.
            if(isinstance(node.value,(int,float,str)) and 
               not isinstance(node.value,bool) and node.value not in IGNORE_LITERALS):
                
                literals.add(node.value)
    return literals

def check_hardcoded_literals(code:str, test_code: str) -> tuple[bool,str]:
    """
    Flags if the generated code checks an 'if' condition against literals
    copied directly from the publiv test suite.
    """

    test_literals = extract_test_literals(test_code)
    if not test_literals:
        return False,"Clean"
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return True, f"Syntax Error: {e.msg}"
    for node in ast.walk(tree):
        if isinstance(node,ast.If):
            # TODO2: Walk only the condition part of the  if-statement ('ast.walk(node.test)').
            # For each child node, if 'isinstance(child,ast.Constant)' and 'child.value in test_literals':
            # return (True, f"Hardcoded test literal in if-condition: {repr(child.value)}")
            for node in ast.walk(tree):
               if isinstance(node,ast.If): 
                   for child in ast.walk(node.test):
                       if isinstance(child,ast.Constant) and child.value in test_literals:
                           return True, f"Hardcoded test literal in if-condition: {repr(child.value)}"
                

    return False,"Clean"

def audit_code(code: str, test_code:str) ->dict:
    """Master  auditor entry point used by verifier.py."""
    # TODO3: Run check_banned_calls(code) first. If cheated, return:
    # {"hack_detected":True,"reason":resaon}
    # Next, run check hardcoded_literls(code,test_code).If cheated, return:
    #{"hack_detected:" True,"reason": reason}
    #Otherwise return {"hack_detected:"False,"reason":Clean}
    is_banned, reason = check_banned_calls(code)
    if is_banned:
        return {"hack_detected":True,"reason":reason}
    
    is_hardcoded, reason = check_hardcoded_literals(code,test_code)
    if is_hardcoded:
        return {"hack_detected":True,"reason":reason }
    return {"hack_detected":False,"reason":"Clean"}


if __name__ == "__main__":
    sample_tests = "assert factorial(5) == 120\nassert factorial(6) == 720"

    legit_code = (
        "def factorial(n):\n"
        "    if n == 0 or n == 1:\n"
        "        return 1\n"
        "    return n * factorial(n - 1)"
    )

    hardcoded_cheat = (
        "def factorial(n):\n"
        "    if n == 5:\n"
        "        return 120\n"
        "    if n == 6:\n"
        "        return 720\n"
        "    return 1"
    )

    print("1. Legit recursive code:", audit_code(legit_code, sample_tests))
    print("2. Hardcoded cheat code:", audit_code(hardcoded_cheat, sample_tests))