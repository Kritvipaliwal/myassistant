import traceback
import runpy
try:
    runpy.run_path('main.py')
except BaseException as e:
    print('CAUGHT BASE EXCEPTION:')
    traceback.print_exc()
