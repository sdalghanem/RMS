import os,sys,threading,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root))
import tempfile
os.chdir(tempfile.mkdtemp(prefix='kafalat-disbursement-browser-'))
os.environ['DJANGO_SETTINGS_MODULE']='RMS.test_settings'
import django
django.setup()
from django.conf import settings
from django.test.utils import setup_databases
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.wsgi import get_wsgi_application
from wsgiref.simple_server import make_server,WSGIRequestHandler
from django.contrib.auth import get_user_model
from Management.models import Profile,Beneficiary,MainProgram,SubProgram
from Accounting.models import FundEntry,SubProgramDisbursement,BeneficiarySupportEntry
from Accounting import services
from decimal import Decimal
assert settings.DATABASES['default']['NAME']==':memory:'
settings.ALLOWED_HOSTS+=['127.0.0.1'];setup_databases(verbosity=0,interactive=False)
u=get_user_model().objects.create_user(username='browser@example.invalid',email='browser@example.invalid',password='Test-Only-2026!')
Profile.objects.create(user=u,role='accountant',phone='0500000001',national_number='1000000001')
main=MainProgram.objects.create(name='برنامج مصطنع',total_donation_amount=0)
sub=SubProgram.objects.create(name='اختبار الصرف',main_program=main,allocated_amount=0)
FundEntry.objects.create(type=FundEntry.Types.GENERAL_DONATION_INCOME,amount=Decimal('0.30'),created_by=u)
services.allocate_to_main_program(main_program=main,amount=Decimal('0.30'),user=u)
services.allocate_to_sub_program(main_program=main,sub_program=sub,amount=Decimal('0.30'),user=u)
for i in range(2):
 Beneficiary.objects.create(first_name='أحمد',father_name='تجريبي',grand_name='جد',last_name='العائلة'+str(i),national_number='990000000'+str(i),gender='male',education_level='p1')
from openpyxl import Workbook
evidence=Path('disbursement-evidence');evidence.mkdir(exist_ok=True)
book=Workbook();sheet=book.active
for row in [['رقم الهوية','المبلغ'],['9900000000','0.10'],['9900000001','0.20'],['9999999999',1]]:sheet.append(row)
book.save(evidence/'synthetic.xlsx')
class Quiet(WSGIRequestHandler):
 def log_message(self,*a):pass
with make_server('127.0.0.1',0,StaticFilesHandler(get_wsgi_application()),handler_class=Quiet) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 node=Path(os.environ.get('NODE_BINARY',str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')))
 result=subprocess.run([str(node),str(Path(__file__).with_suffix('.cjs')),str(server.server_port),*sys.argv[1:]])
 print('BROWSER_EVIDENCE',Path.cwd())
 print('ORDERS',SubProgramDisbursement.objects.count(),'SUPPORT',BeneficiarySupportEntry.objects.count(),'FUND',services.get_fund_balance(),'PROGRAM',services.get_sub_program_balance(sub))
 if result.returncode==0:
  assert SubProgramDisbursement.objects.count()==1 and BeneficiarySupportEntry.objects.count()==2
  assert services.get_fund_balance()==0 and services.get_sub_program_balance(sub)==0
 server.shutdown();sys.exit(result.returncode)
