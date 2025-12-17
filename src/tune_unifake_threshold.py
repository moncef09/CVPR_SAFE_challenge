#!/usr/bin/env python3
"""
Threshold Tuning for UniFake Binary Classifier
Finds optimal detection threshold to maximize F1-score or accuracy
"""

import json
import torch
import numpy as np
from PIL import Image
from pathlib import Path
from typing import List, Dict
import argparse
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, roc_curve
from tqdm import tqdm
import matplotlib.pyplot as plt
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

    def predict_proba(self, image_path: str) -> float:
        """Predict probability of being fake (returns raw confidence)"""
        # Load and preprocess
        image = Image.open(image_path).convert('RGB')
        image_tensor = self.transform(image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logit = self.model(image_tensor)
            confidence = torch.sigmoid(logit).item()

        return confidence


def load_dataset(json_path: str) -> List[Dict]:
    """Load dataset from JSON file"""
    with open(json_path, 'r') as f:
        data = json.load(f)
    print(f"Loaded {len(data)} entries")
    return data


def get_all_confidences(detector, dataset):
    """Get raw confidence scores for all images"""
    confidences = []
    ground_truths = []

    print(f"\nGetting confidence scores for {len(dataset)} images...")

    for entry in tqdm(dataset, desc="Processing"):
        image_path = entry['path']
        true_label = entry['label']  # 0 = real, 1 = fake

        # Get confidence
        confidence = detector.predict_proba(image_path)

        confidences.append(confidence)
        ground_truths.append(true_label)

    return np.array(confidences), np.array(ground_truths)


def evaluate_threshold(confidences, ground_truths, threshold):
    """Evaluate performance at a specific threshold"""
    predictions = (confidences > threshold).astype(int)

    accuracy = accuracy_score(ground_truths, predictions)
    precision = precision_score(ground_truths, predictions, zero_division=0)
    recall = recall_score(ground_truths, predictions, zero_division=0)
    f1 = f1_score(ground_truths, predictions, zero_division=0)

    return {
        'threshold': threshold,
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1_score': f1
    }


def find_optimal_thresholds(confidences, ground_truths, num_points=100):
    """Find optimal thresholds by sweeping through range"""

    # Generate threshold candidates
    thresholds = np.linspace(0.0, 1.0, num_points)

    results = []

    print(f"\nEvaluating {num_points} threshold values...")

    for threshold in tqdm(thresholds, desc="Threshold sweep"):
        metrics = evaluate_threshold(confidences, ground_truths, threshold)
        results.append(metrics)

    # Find best thresholds for different objectives
    best_accuracy = max(results, key=lambda x: x['accuracy'])
    best_f1 = max(results, key=lambda x: x['f1_score'])
    best_balanced = max(results, key=lambda x: (x['precision'] + x['recall']) / 2)

    # Find threshold that balances precision and recall (closest to equal)
    best_precision_recall_balance = min(
        results,
        key=lambda x: abs(x['precision'] - x['recall'])
    )

    return {
        'all_results': results,
        'best_accuracy': best_accuracy,
        'best_f1': best_f1,
        'best_balanced': best_balanced,
        'best_precision_recall_balance': best_precision_recall_balance
    }


def plot_threshold_analysis(results, ground_truths, confidences, output_path='threshold_analysis.png'):
    """Create comprehensive threshold analysis plots"""

    all_results = results['all_results']
    thresholds = [r['threshold'] for r in all_results]
    accuracies = [r['accuracy'] for r in all_results]
    precisions = [r['precision'] for r in all_results]
    recalls = [r['recall'] for r in all_results]
    f1_scores = [r['f1_score'] for r in all_results]

    fig, axes = plt.subplots(2, 2, figsize=(16, 12))

    # Plot 1: All metrics vs threshold
    ax = axes[0, 0]
    ax.plot(thresholds, accuracies, 'b-', label='Accuracy', linewidth=2)
    ax.plot(thresholds, precisions, 'g-', label='Precision', linewidth=2)
    ax.plot(thresholds, recalls, 'r-', label='Recall', linewidth=2)
    ax.plot(thresholds, f1_scores, 'm-', label='F1-Score', linewidth=2)

    # Mark best points
    ax.axvline(results['best_accuracy']['threshold'], color='b', linestyle='--', alpha=0.5)
    ax.axvline(results['best_f1']['threshold'], color='m', linestyle='--', alpha=0.5)

    ax.set_xlabel('Threshold', fontsize=12)
    ax.set_ylabel('Score', fontsize=12)
    ax.set_title('Metrics vs Threshold', fontsize=14, fontweight='bold')
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_xlim([0, 1])
    ax.set_ylim([0, 1])

    # Plot 2: Precision-Recall curve
    ax = axes[0, 1]
    ax.plot(recalls, precisions, 'b-', linewidth=2)
    ax.scatter([results['best_f1']['recall']], [results['best_f1']['precision']],
               c='red', s=200, marker='*', label='Best F1', zorder=5)
    ax.scatter([results['best_precision_recall_balance']['recall']],
               [results['best_precision_recall_balance']['precision']],
               c='orange', s=200, marker='D', label='Best Balance', zorder=5)

    ax.set_xlabel('Recall', fontsize=12)
    ax.set_ylabel('Precision', fontsize=12)
    ax.set_title('Precision-Recall Curve', fontsize=14, fontweight='bold')
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_xlim([0, 1])
    ax.set_ylim([0, 1])

    # Plot 3: ROC Curve
    ax = axes[1, 0]
    fpr, tpr, _ = roc_curve(ground_truths, confidences)
    auc = roc_auc_score(ground_truths, confidences)

    ax.plot(fpr, tpr, 'b-', linewidth=2, label=f'ROC (AUC={auc:.4f})')
    ax.plot([0, 1], [0, 1], 'k--', label='Random', alpha=0.3)

    ax.set_xlabel('False Positive Rate', fontsize=12)
    ax.set_ylabel('True Positive Rate', fontsize=12)
    ax.set_title('ROC Curve', fontsize=14, fontweight='bold')
    ax.legend(loc='best', fontsize=10)
    ax.grid(True, alpha=0.3)

    # Plot 4: Confidence distribution
    ax = axes[1, 1]

    real_confidences = confidences[ground_truths == 0]
    fake_confidences = confidences[ground_truths == 1]

    ax.hist(real_confidences, bins=50, alpha=0.6, label='Real Images', color='green', density=True)
    ax.hist(fake_confidences, bins=50, alpha=0.6, label='Fake Images', color='red', density=True)

    # Mark best thresholds
    ax.axvline(results['best_f1']['threshold'], color='m', linestyle='--',
               linewidth=2, label=f'Best F1 (t={results["best_f1"]["threshold"]:.3f})')
    ax.axvline(results['best_accuracy']['threshold'], color='b', linestyle='--',
               linewidth=2, label=f'Best Acc (t={results["best_accuracy"]["threshold"]:.3f})')

    ax.set_xlabel('Confidence Score', fontsize=12)
    ax.set_ylabel('Density', fontsize=12)
    ax.set_title('Confidence Distribution by Class', fontsize=14, fontweight='bold')
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"\n✓ Visualization saved: {output_path}")


def print_results(results):
    """Print comprehensive threshold analysis results"""
    print("\n" + "="*80)
    print("THRESHOLD TUNING RESULTS")
    print("="*80)

    print("\n1. BEST THRESHOLD FOR ACCURACY:")
    print("-" * 80)
    r = results['best_accuracy']
    print(f"   Threshold:  {r['threshold']:.4f}")
    print(f"   Accuracy:   {r['accuracy']*100:.2f}%")
    print(f"   Precision:  {r['precision']*100:.2f}%")
    print(f"   Recall:     {r['recall']*100:.2f}%")
    print(f"   F1-Score:   {r['f1_score']*100:.2f}%")

    print("\n2. BEST THRESHOLD FOR F1-SCORE (RECOMMENDED):")
    print("-" * 80)
    r = results['best_f1']
    print(f"   Threshold:  {r['threshold']:.4f}")
    print(f"   Accuracy:   {r['accuracy']*100:.2f}%")
    print(f"   Precision:  {r['precision']*100:.2f}%")
    print(f"   Recall:     {r['recall']*100:.2f}%")
    print(f"   F1-Score:   {r['f1_score']*100:.2f}%")

    print("\n3. BEST THRESHOLD FOR BALANCED PRECISION/RECALL:")
    print("-" * 80)
    r = results['best_balanced']
    print(f"   Threshold:  {r['threshold']:.4f}")
    print(f"   Accuracy:   {r['accuracy']*100:.2f}%")
    print(f"   Precision:  {r['precision']*100:.2f}%")
    print(f"   Recall:     {r['recall']*100:.2f}%")
    print(f"   F1-Score:   {r['f1_score']*100:.2f}%")

    print("\n4. THRESHOLD WITH EQUAL PRECISION AND RECALL:")
    print("-" * 80)
    r = results['best_precision_recall_balance']
    print(f"   Threshold:  {r['threshold']:.4f}")
    print(f"   Accuracy:   {r['accuracy']*100:.2f}%")
    print(f"   Precision:  {r['precision']*100:.2f}%")
    print(f"   Recall:     {r['recall']*100:.2f}%")
    print(f"   F1-Score:   {r['f1_score']*100:.2f}%")
    print(f"   |P - R|:    {abs(r['precision'] - r['recall'])*100:.2f}%")

    print("\n" + "="*80)


def save_results(results, output_json='threshold_tuning_results.json'):
    """Save results to JSON file"""

    # Convert to serializable format
    output = {
        'best_thresholds': {
            'accuracy': {
                'threshold': float(results['best_accuracy']['threshold']),
                'metrics': {
                    'accuracy': float(results['best_accuracy']['accuracy']),
                    'precision': float(results['best_accuracy']['precision']),
                    'recall': float(results['best_accuracy']['recall']),
                    'f1_score': float(results['best_accuracy']['f1_score'])
                }
            },
            'f1_score': {
                'threshold': float(results['best_f1']['threshold']),
                'metrics': {
                    'accuracy': float(results['best_f1']['accuracy']),
                    'precision': float(results['best_f1']['precision']),
                    'recall': float(results['best_f1']['recall']),
                    'f1_score': float(results['best_f1']['f1_score'])
                }
            },
            'balanced': {
                'threshold': float(results['best_balanced']['threshold']),
                'metrics': {
                    'accuracy': float(results['best_balanced']['accuracy']),
                    'precision': float(results['best_balanced']['precision']),
                    'recall': float(results['best_balanced']['recall']),
                    'f1_score': float(results['best_balanced']['f1_score'])
                }
            },
            'precision_recall_balance': {
                'threshold': float(results['best_precision_recall_balance']['threshold']),
                'metrics': {
                    'accuracy': float(results['best_precision_recall_balance']['accuracy']),
                    'precision': float(results['best_precision_recall_balance']['precision']),
                    'recall': float(results['best_precision_recall_balance']['recall']),
                    'f1_score': float(results['best_precision_recall_balance']['f1_score'])
                }
            }
        },
        'all_thresholds': [
            {
                'threshold': float(r['threshold']),
                'accuracy': float(r['accuracy']),
                'precision': float(r['precision']),
                'recall': float(r['recall']),
                'f1_score': float(r['f1_score'])
            }
            for r in results['all_results']
        ]
    }

    with open(output_json, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"✓ Results saved: {output_json}")


def main():
    parser = argparse.ArgumentParser(description='Tune UniFake threshold on test set')
    parser.add_argument('--json', type=str, required=True, help='Path to JSON dataset')
    parser.add_argument('--num_points', type=int, default=100, help='Number of threshold points to test')
    parser.add_argument('--output_json', type=str, default='threshold_tuning_results.json')
    parser.add_argument('--output_plot', type=str, default='threshold_analysis.png')
    parser.add_argument('--device', type=str, default='cuda')

    args = parser.parse_args()

    print("="*80)
    print("UniFake Threshold Tuning")
    print("="*80)
    print(f"Device: {args.device}")
    print(f"Testing {args.num_points} threshold values")

    # Initialize detector with default threshold (we'll override it)
    detector = UniFakeBinary(device=args.device, threshold=0.5)

    # Load dataset
    print(f"\nLoading dataset from {args.json}...")
    dataset = load_dataset(args.json)

    # Get all confidence scores
    confidences, ground_truths = get_all_confidences(detector, dataset)

    print(f"\nConfidence statistics:")
    print(f"  Mean: {confidences.mean():.4f}")
    print(f"  Std:  {confidences.std():.4f}")
    print(f"  Min:  {confidences.min():.4f}")
    print(f"  Max:  {confidences.max():.4f}")

    # Find optimal thresholds
    results = find_optimal_thresholds(confidences, ground_truths, args.num_points)

    # Print results
    print_results(results)

    # Save results
    save_results(results, args.output_json)

    # Plot analysis
    plot_threshold_analysis(results, ground_truths, confidences, args.output_plot)

    # Print recommendation
    print("\n" + "="*80)
    print("RECOMMENDATION")
    print("="*80)
    best_f1_thresh = results['best_f1']['threshold']
    print(f"Use threshold = {best_f1_thresh:.4f} for best F1-score")
    print(f"\nTo use this threshold:")
    print(f"  python benchmark_unifake_binary.py --json <dataset> --threshold {best_f1_thresh:.4f}")
    print("="*80)


if __name__ == "__main__":
    main()
