Run file main.py to launch dash app.
load environment yml file in for python 3.10 environment
load requirements txt file
use linux or windows-(gpu version)

for amd users:
for conda:
conda mamba env create -f environment.yml
for mamba:
mamba env create -f environment.yml

pip install torch-directml
pip install -r requirements.txt 

verify gpu (amd):
python -c "import torch; import torch_directml; dml = torch_directml.device(); t = torch.tensor([1, 2, 3]).to(dml); print(t); print('Device:', t.device)"