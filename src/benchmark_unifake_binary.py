#!/usr/bin/env python3
"""
Fast Binary Classification Benchmark using ONLY UniFake (no forensic analysis)
This skips Stage 2/3 for speed - only uses CLIP ViT-L/14 for fake detection
"""

import json
import torch
import numpy as np
from PIL import Image
from pathlib import Path
from typing import List, Dict
import argparse
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from tqdm import tqdm
import csv
import sys
import warnings
warnings.filterwarnings('ignore')

# Add UniversalFakeDetect to path
sys.path.insert(0, str(Path(__file__).parent / "UniversalFakeDetect"))

from models import get_model
import torchvision.transforms as transforms


class UniFakeBinary:
    """Fast binary classifier using only UniFake CLIP model"""

    def __init__(self, device='cuda', threshold=0.5, weights_path=None):
        self.device = device
        self.threshold = threshold

        print(f"Loading UniversalFakeDetect (CLIP ViT-L/14)...")

        # Create model
        self.model = get_model('CLIP:ViT-L/14')

        # Load weights
        if weights_path is None:
            weights_path = "UniversalFakeDetect/pretrained_weights/fc_weights.pth"

        checkpoint = torch.load(weights_path, map_location='cpu')
        self.model.fc.load_state_dict(checkpoint)
        print(f"✓ Loaded weights from {weights_path}")

        self.model = self.model.to(device)
        self.model.eval()

        # CLIP preprocessing
        self.transform = transforms.Compose([
            transforms.Resize(224),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.48145466, 0.4578275, 0.40821073],
                               std=[0.26862954, 0.26130258, 0.27577711])
        ])

    def predict(self, image_path: str) -> tuple:
        """Predict if image is fake. Returns (is_fake, confidence)"""
        # Load and preprocess
        image = Image.open(image_path).convert('RGB')
        image_tensor = self.transform(image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logit = self.model(image_tensor)
            confidence = torch.sigmoid(logit).item()

        is_fake = confidence > self.threshold
        return is_fake, confidence


def load_dataset(json_path: str) -> List[Dict]:
    """Load dataset from JSON file"""
    with open(json_path, 'r') as f:
        data = json.load(f)
    print(f"Loaded {len(data)} entries")
    return data


def evaluate(detector, dataset, output_csv, output_json):
    """Evaluate on binary classification"""
    predictions = []
    ground_truths = []
    confidences = []
    details = []

    print(f"\nEvaluating on {len(dataset)} images...")

    for entry in tqdm(dataset, desc="Processing"):
        image_path = entry['path']
        true_label = entry['label']  # 0 = real, 1 = fake

        # Predict
        is_fake, confidence = detector.predict(image_path)
        predicted = 1 if is_fake else 0

        predictions.append(predicted)
        ground_truths.append(true_label)
        confidences.append(confidence)

        details.append({
            'image_path': image_path,
            'true_label': true_label,
            'predicted': predicted,
            'confidence': confidence,
            'correct': predicted == true_label
        })

    # Calculate metrics
    predictions = np.array(predictions)
    ground_truths = np.array(ground_truths)
    confidences = np.array(confidences)

    accuracy = accuracy_score(ground_truths, predictions)
    precision = precision_score(ground_truths, predictions, zero_division=0)
    recall = recall_score(ground_truths, predictions, zero_division=0)
    f1 = f1_score(ground_truths, predictions, zero_division=0)

    try:
        auc = roc_auc_score(ground_truths, confidences)
    except:
        auc = 0.0

    cm = confusion_matrix(ground_truths, predictions)

    metrics = {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1_score': f1,
        'auc': auc,
        'confusion_matrix': cm.tolist(),
        'total_samples': len(dataset),
        'true_positives': int(cm[1, 1]) if cm.shape[0] > 1 else 0,
        'true_negatives': int(cm[0, 0]),
        'false_positives': int(cm[0, 1]) if cm.shape[1] > 1 else 0,
        'false_negatives': int(cm[1, 0]) if cm.shape[0] > 1 else 0
    }

    # Save results
    print(f"\nSaving results...")

    with open(output_csv, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=details[0].keys())
        writer.writeheader()
        writer.writerows(details)

    with open(output_json, 'w') as f:
        json.dump({'metrics': metrics, 'details': details}, f, indent=2)

    print(f"✓ Results saved to {output_csv}")
    print(f"✓ Detailed results saved to {output_json}")

    return metrics


def print_results(metrics):
    """Print formatted results"""
    print("\n" + "="*60)
    print("UniFake Binary Classification Results")
    print("="*60)
    print(f"  Accuracy:  {metrics['accuracy']*100:.2f}%")
    print(f"  Precision: {metrics['precision']*100:.2f}%")
    print(f"  Recall:    {metrics['recall']*100:.2f}%")
    print(f"  F1-Score:  {metrics['f1_score']*100:.2f}%")
    if metrics['auc'] > 0:
        print(f"  AUC:       {metrics['auc']:.4f}")
    print(f"\nConfusion Matrix:")
    print(f"  TN: {metrics['true_negatives']}, FP: {metrics['false_positives']}")
    print(f"  FN: {metrics['false_negatives']}, TP: {metrics['true_positives']}")
    print("="*60)


def main():
    parser = argparse.ArgumentParser(description='Fast UniFake Binary Benchmark')
    parser.add_argument('--json', type=str, required=True, help='Path to JSON dataset')
    parser.add_argument('--threshold', type=float, default=0.5, help='Detection threshold')
    parser.add_argument('--output_csv', type=str, default='unifake_binary_results.csv')
    parser.add_argument('--output_json', type=str, default='unifake_binary_results.json')
    parser.add_argument('--device', type=str, default='cuda')

    args = parser.parse_args()

    print("="*60)
    print("UniFake Binary Classification Benchmark (FAST)")
    print("="*60)
    print(f"\nDetection threshold: {args.threshold}")
    print(f"Device: {args.device}")

    # Initialize detector
    detector = UniFakeBinary(device=args.device, threshold=args.threshold)

    # Load dataset
    print(f"\nLoading dataset from {args.json}...")
    dataset = load_dataset(args.json)

    # Evaluate
    metrics = evaluate(detector, dataset, args.output_csv, args.output_json)

    # Print results
    print_results(metrics)


if __name__ == "__main__":
    main()
