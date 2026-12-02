# Google Colab GPU Training & Artifact Sync Guide

This guide describes how to run high-speed GPU training for all 15 MVTec AD categories on Google Colab, save trained weights to Google Drive, and sync them back to your local Streamlit application.

---

## 1. Quick Architecture Overview

```
Google Colab (NVIDIA T4 / V100 GPU)
  ├── 1. Downloads dataset archive in ~45 seconds (Colab's 1 Gbps connection)
  ├── 2. Mounts your Google Drive at /content/drive/MyDrive/Industrial_AI_Vision_Artifacts/
  ├── 3. Step 4: Runs benchmark on 'bottle' (measures exact GPU epoch time)
  ├── 4. Step 5: Trains Autoencoders & PatchCore memory banks for all 15 categories
  └── 5. Auto-saves best_model.pt, memory_bank.npy, and metadata.json to Google Drive
```

---

## 2. Step-by-Step Instructions

### Step 1: Open Notebook in Google Colab
1. Navigate to [Google Colab](https://colab.research.google.com/).
2. Click **Upload** and upload:
   `notebooks/colab_mvtec15_gpu_training.ipynb`
3. In Colab, switch to GPU:
   - Click **Runtime** -> **Change runtime type**
   - Select **T4 GPU** (or any available GPU)
   - Click **Save**

### Step 2: Upload Project Source Code (or Clone Repo)
Run Cell 2 to set up dependencies, or upload your `src/` folder to `/content/src/` in Colab.

### Step 3: Run the Single-Category Benchmark
- Execute **Step 4: Benchmark One Category First**.
- This tests GPU memory, records exact seconds per epoch on `bottle`, and displays an estimated total runtime before launching the full run.

### Step 4: Confirm and Launch Full 15-Category Run
- Once the benchmark verifies that the environment and dataset access are functioning, run **Step 5: Full 15-Category Training Pipeline**.
- The training loop automatically saves checkpoints to your Google Drive under:
  `MyDrive/Industrial_AI_Vision_Artifacts/autoencoder/<category>/`
  `MyDrive/Industrial_AI_Vision_Artifacts/patchcore/<category>/`

---

## 3. Syncing Artifacts Back to Local Streamlit App

Once Colab finishes training:
1. Download the `Industrial_AI_Vision_Artifacts` folder from your Google Drive.
2. Copy its contents into your local project directory:
   - Place Autoencoders into `artifacts/autoencoder/<category>/`
   - Place PatchCore into `artifacts/patchcore/<category>/`
3. Refresh the Streamlit app. The **Category Coverage** KPI on the Dashboard will automatically update to `15 / 15`, and all 15 categories will be available in Inspection Studio and Live Demo Centre.
