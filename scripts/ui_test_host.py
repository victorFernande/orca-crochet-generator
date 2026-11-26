"""Host de teste offline: conecta a interface ao controlador Python real."""
from pathlib import Path
import os
import sys
import json
import shutil
import types
import io
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from sdk_test_support import install_test_sdk
install_test_sdk()
sys.dont_write_bytecode = True
for tag in (f'cp{sys.version_info.major}{sys.version_info.minor}', 'cp312'):
    path=Path(os.environ.get('APPDATA',''))/'OrcaSlicer/python/packages'/tag
    if path.is_dir(): sys.path.insert(0,str(path))
os.environ['APPDATA']=str(ROOT/'test-output/runtime')
sys.path.insert(0,str(ROOT/'src'))
import numpy as np
from crochet_studio.studio_ui import get_studio_html
from crochet_studio.mesh_generator import MeshData
from crochet_studio.model_import import import_model
from crochet_studio.exporters import write_binary_stl,write_orca_3mf
from crochet_studio import plugin_main
from crochet_studio.plugin_main import CrochetStudioPageCapability

out=ROOT/'test-output'
out.mkdir(exist_ok=True)
if '--html' in sys.argv:
    for mode in ('page','dock'):
        (out/f'{mode}.html').write_text(get_studio_html(mode),encoding='utf-8')
    a=MeshData([[0,0,0],[20,0,0],[0,20,0],[0,0,20]],[[0,2,1],[0,1,3],[0,3,2],[1,2,3]],'Parte_A')
    b=MeshData(a.vertices+np.array([30,0,0]),a.faces,'Parte_B')
    b.triangle_slots[:]=2;b.slot_colors={2:'#FFB74D'}
    write_binary_stl(out/'fixture.stl',a)
    other=MeshData(a.vertices+np.array([300,0,0]),a.faces,'Outra_bandeja')
    write_orca_3mf(out/'fixture.3mf',[a,b,other])
    # Native project metadata: two occupied plates plus an empty third one.
    raw=(out/'fixture.3mf').read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as source,zipfile.ZipFile(out/'fixture.3mf','w',zipfile.ZIP_DEFLATED) as target:
        config=ET.fromstring(source.read('Metadata/model_settings.config'))
        for plate_id,object_ids in [(1,[1,2]),(2,[3]),(3,[])]:
            plate=ET.SubElement(config,'plate');ET.SubElement(plate,'metadata',key='plater_id',value=str(plate_id))
            for object_id in object_ids:
                instance=ET.SubElement(plate,'model_instance')
                ET.SubElement(instance,'metadata',key='object_id',value=str(object_id))
                ET.SubElement(instance,'metadata',key='instance_id',value='0')
                ET.SubElement(instance,'metadata',key='identify_id',value=str(100+object_id))
        for name in source.namelist():
            target.writestr(name,ET.tostring(config) if name=='Metadata/model_settings.config' else source.read(name))
else:
    active_plate=0
    if '--mock-plate' in sys.argv:
        class TestPlater:
            def export_3mf_copy(self,path):shutil.copyfile(out/'fixture.3mf',path)
            def project_path(self):return str(out/'fixture.3mf')
        plugin_main.orca.host.plater=lambda:TestPlater()
        plugin_main.orca.host.model=lambda:types.SimpleNamespace(current_plate_index=lambda:active_plate)
        def test_dispatch(paths):
            if not all(Path(p).is_file() for p in paths):raise ValueError('Missing output')
            if any(len(import_model(Path(p).read_bytes(),Path(p).name))!=1 for p in paths):raise ValueError('Output contains unselected objects')
            return True,'Bandeja substituta de teste; nenhum host nativo foi alterado.'
        plugin_main.dispatch_files_to_plater=test_dispatch
    controller=CrochetStudioPageCapability()
    for line in sys.stdin:
        result=[];controller.post_message=result.append
        message=json.loads(line)
        if '--mock-plate' in sys.argv and message.get('type')=='test_select_plate':
            active_plate=int(message['index'])
        else:
            controller.on_message(message)
        print(json.dumps(result,ensure_ascii=True,separators=(',',':')),flush=True)
