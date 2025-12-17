"""
SAFE Challenge 2025: GPU-Accelerated 4-Class Pipeline (v4)
Sequential Ensemble Cascade with GPU-accelerated Stage 2/3

Pipeline:
    Stage 1: Global Detection using UniversalFakeDetect (CLIP ViT-L/14) [GPU]
    Stage 2: GPU-Accelerated Localization (Class 0 vs 2/3) [GPU]
    Stage 3: GPU-Accelerated Manipulation Type Analysis (Class 2 vs 3) [GPU]
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from PIL import Image
import torchvision.transforms as transforms
from typing import Tuple, Dict, Optional
import warnings
import sys
from pathlib import Path
warnings.filterwarnings('ignore')

# Add UniversalFakeDetect to path
sys.path.insert(0, str(Path(__file__).parent / "UniversalFakeDetect"))

# ============================================================================
# STAGE 1: UniversalFakeDetect (CLIP ViT-L/14 + Linear Classifier)
# ============================================================================

class UniversalFakeDetect:
    """
    Detects fully synthesized images (Class 1) using UniFake (CLIP ViT-L/14).
    Trained to detect images from modern generators including diffusion models.
    """

    def __init__(self, device='cuda', confidence_threshold=0.0101, weights_path=None):
        self.device = device
        self.threshold = confidence_threshold

        print(f"Loading UniversalFakeDetect (CLIP ViT-L/14)...")

        # Import UniFake model
        from models import get_model

        # Create model
        self.model = get_model('CLIP:ViT-L/14')

        # Load pre-trained weights
        if weights_path is None:
            weights_path = "UniversalFakeDetect/pretrained_weights/fc_weights.pth"

        try:
            checkpoint = torch.load(weights_path, map_location='cpu')
            # Load only the linear classifier weights
            self.model.fc.load_state_dict(checkpoint)
            print(f"✓ Loaded UniFake weights from {weights_path}")
        except Exception as e:
            print(f"WARNING: Could not load weights: {e}")

        self.model = self.model.to(device)
        self.model.eval()

        # Preprocessing transform (CLIP standard)
        self.transform = transforms.Compose([
            transforms.Resize(224),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.48145466, 0.4578275, 0.40821073],
                               std=[0.26862954, 0.26130258, 0.27577711])
        ])

    def predict(self, image: np.ndarray) -> Tuple[bool, float]:
        """
        Predict if image is fake.

        Returns:
            (is_fake, confidence): confidence is probability of being fake
        """
        # Convert to PIL
        if isinstance(image, np.ndarray):
            if image.dtype == np.uint8:
                pil_image = Image.fromarray(image)
            else:
                pil_image = Image.fromarray((image * 255).astype(np.uint8))
        else:
            pil_image = image

        # Ensure RGB
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')

        # Preprocess
        image_tensor = self.transform(pil_image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            # Get logit
            logit = self.model(image_tensor)
            # Apply sigmoid to get probability
            confidence = torch.sigmoid(logit).item()

        is_fake = confidence > self.threshold
        return is_fake, confidence


# ============================================================================
# STAGE 2: GPU-Accelerated Manipulation Localization
# ============================================================================

class GPUManipulationLocalizer:
    """
    GPU-accelerated localization using PyTorch operations.
    Detects local manipulations using forensic features.
    """

    def __init__(self, device='cuda', anomaly_threshold=0.3):
        self.device = device
        self.threshold = anomaly_threshold

        # Pre-define filters for GPU
        self._setup_filters()

    def _setup_filters(self):
        """Setup GPU filters for edge detection and noise analysis"""
        # Sobel filters for edge detection
        sobel_x = torch.tensor([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]],
                               dtype=torch.float32, device=self.device).view(1, 1, 3, 3)
        sobel_y = torch.tensor([[-1, -2, -1], [0, 0, 0], [1, 2, 1]],
                               dtype=torch.float32, device=self.device).view(1, 1, 3, 3)

        self.sobel_x = sobel_x
        self.sobel_y = sobel_y

        # Gaussian filter for noise estimation (approximates median filter)
        gaussian_kernel = self._gaussian_kernel_2d(5, 1.0)
        self.gaussian_filter = gaussian_kernel.view(1, 1, 5, 5).to(self.device)

    def _gaussian_kernel_2d(self, kernel_size, sigma):
        """Create 2D Gaussian kernel"""
        x = torch.arange(kernel_size, dtype=torch.float32) - kernel_size // 2
        gauss = torch.exp(-x.pow(2) / (2 * sigma**2))
        kernel = gauss.unsqueeze(-1) @ gauss.unsqueeze(0)
        return kernel / kernel.sum()

    def detect_local_anomalies(self, image: np.ndarray) -> Tuple[bool, float, np.ndarray]:
        """
        GPU-accelerated detection of local manipulations.

        Returns:
            (has_manipulation, anomaly_score, anomaly_map)
        """
        # Convert image to PyTorch tensor
        if len(image.shape) == 2:
            # Grayscale
            img_tensor = torch.from_numpy(image).float().to(self.device)
            img_tensor = img_tensor.unsqueeze(0).unsqueeze(0)  # [1, 1, H, W]
        else:
            # RGB - convert to grayscale using luminance formula
            img_tensor = torch.from_numpy(image).float().to(self.device)
            # RGB to grayscale: 0.299*R + 0.587*G + 0.114*B
            img_tensor = 0.299 * img_tensor[:, :, 0] + 0.587 * img_tensor[:, :, 1] + 0.114 * img_tensor[:, :, 2]
            img_tensor = img_tensor.unsqueeze(0).unsqueeze(0)  # [1, 1, H, W]

        # 1. GPU-Accelerated Noise Analysis
        noise_map = self._analyze_noise_gpu(img_tensor)

        # 2. GPU-Accelerated Edge Detection
        edge_map = self._analyze_edges_gpu(img_tensor)

        # 3. Simple high-frequency analysis (replaces DCT)
        freq_map = self._analyze_frequencies_gpu(img_tensor)

        # Combine maps (weighted average)
        combined_map = (noise_map * 0.4 + edge_map * 0.3 + freq_map * 0.3)

        # Calculate anomaly score (95th percentile)
        anomaly_score = float(torch.quantile(combined_map, 0.95).cpu().item())

        has_manipulation = anomaly_score > self.threshold

        # Convert back to numpy for compatibility
        combined_map_np = combined_map.squeeze().cpu().numpy()

        return has_manipulation, anomaly_score, combined_map_np

    def _analyze_noise_gpu(self, img_tensor: torch.Tensor) -> torch.Tensor:
        """GPU-accelerated noise pattern analysis"""
        # Estimate noise using Gaussian smoothing (approximates median filter)
        smoothed = F.conv2d(img_tensor, self.gaussian_filter, padding=2)
        noise = torch.abs(img_tensor - smoothed)

        # Local variance using average pooling
        noise_sq = noise ** 2
        local_variance = F.avg_pool2d(noise_sq, kernel_size=15, stride=1, padding=7)

        # Normalize
        max_val = local_variance.max()
        if max_val > 0:
            local_variance = local_variance / max_val

        return local_variance

    def _analyze_edges_gpu(self, img_tensor: torch.Tensor) -> torch.Tensor:
        """GPU-accelerated edge detection using Sobel filters"""
        # Apply Sobel filters
        edges_x = F.conv2d(img_tensor, self.sobel_x, padding=1)
        edges_y = F.conv2d(img_tensor, self.sobel_y, padding=1)

        # Edge magnitude
        edge_magnitude = torch.sqrt(edges_x**2 + edges_y**2)

        # Normalize
        max_val = edge_magnitude.max()
        if max_val > 0:
            edge_magnitude = edge_magnitude / max_val

        return edge_magnitude

    def _analyze_frequencies_gpu(self, img_tensor: torch.Tensor) -> torch.Tensor:
        """GPU-accelerated high-frequency analysis using Laplacian"""
        # Laplacian kernel for high-frequency detection
        laplacian = torch.tensor([[0, 1, 0], [1, -4, 1], [0, 1, 0]],
                                 dtype=torch.float32, device=self.device).view(1, 1, 3, 3)

        # Apply Laplacian
        high_freq = torch.abs(F.conv2d(img_tensor, laplacian, padding=1))

        # Normalize
        max_val = high_freq.max()
        if max_val > 0:
            high_freq = high_freq / max_val

        return high_freq


# ============================================================================
# STAGE 3: GPU-Accelerated Manipulation Type Analyzer
# ============================================================================

class GPUManipulationTypeAnalyzer:
    """
    GPU-accelerated analysis to distinguish between Class 2 and Class 3.
    """

    def __init__(self, device='cuda'):
        self.device = device

    def analyze(self, image: np.ndarray, anomaly_map: np.ndarray) -> int:
        """
        Classify manipulation type using GPU acceleration.

        Returns:
            2 for Locally Edited (copy-move, splicing)
            3 for Locally Synthesized (in-painting, object insertion)
        """
        # Convert to tensors
        img_tensor = torch.from_numpy(image).float().to(self.device)
        anomaly_tensor = torch.from_numpy(anomaly_map).float().to(self.device)

        # Get the manipulated region mask
        threshold = torch.quantile(anomaly_tensor, 0.90)
        mask = (anomaly_tensor > threshold).float()

        # Feature 1: Texture consistency (GPU)
        texture_score = self._analyze_texture_gpu(img_tensor, mask)

        # Feature 2: Edge characteristics (GPU)
        edge_score = self._analyze_edge_sharpness_gpu(img_tensor, mask)

        # Feature 3: Color distribution (GPU)
        color_score = self._analyze_color_distribution_gpu(img_tensor, mask)

        # Decision logic
        synthesis_score = texture_score * 0.4 + (1 - edge_score) * 0.3 + color_score * 0.3

        if synthesis_score > 0.5:
            return 3  # Locally Synthesized
        else:
            return 2  # Locally Edited

    def _analyze_texture_gpu(self, img_tensor: torch.Tensor, mask: torch.Tensor) -> float:
        """GPU-accelerated texture analysis"""
        # Convert to grayscale if needed
        if len(img_tensor.shape) == 3:
            gray = 0.299 * img_tensor[:, :, 0] + 0.587 * img_tensor[:, :, 1] + 0.114 * img_tensor[:, :, 2]
        else:
            gray = img_tensor

        # Get masked region
        masked_region = gray[mask > 0]

        if len(masked_region) == 0:
            return 0.5

        # Calculate variance (lower variance suggests AI generation)
        texture_variance = torch.var(masked_region).item()

        # Normalize score
        score = 1.0 / (1.0 + texture_variance / 1000.0)
        return float(np.clip(score, 0, 1))

    def _analyze_edge_sharpness_gpu(self, img_tensor: torch.Tensor, mask: torch.Tensor) -> float:
        """GPU-accelerated edge sharpness analysis"""
        # Convert to grayscale if needed
        if len(img_tensor.shape) == 3:
            gray = 0.299 * img_tensor[:, :, 0] + 0.587 * img_tensor[:, :, 1] + 0.114 * img_tensor[:, :, 2]
        else:
            gray = img_tensor

        # Simple edge detection using gradient
        gray_unsq = gray.unsqueeze(0).unsqueeze(0)

        # Sobel filter
        sobel_x = torch.tensor([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]],
                               dtype=torch.float32, device=self.device).view(1, 1, 3, 3)
        sobel_y = torch.tensor([[-1, -2, -1], [0, 0, 0], [1, 2, 1]],
                               dtype=torch.float32, device=self.device).view(1, 1, 3, 3)

        edges_x = F.conv2d(gray_unsq, sobel_x, padding=1)
        edges_y = F.conv2d(gray_unsq, sobel_y, padding=1)
        edges = torch.sqrt(edges_x**2 + edges_y**2).squeeze()

        # Measure edge strength at mask boundaries
        mask_edges = edges[mask > 0]

        if len(mask_edges) == 0:
            return 0.5

        edge_strength = float(mask_edges.sum().item() / (mask.sum().item() + 1))
        return float(np.clip(edge_strength / 10.0, 0, 1))  # Normalize

    def _analyze_color_distribution_gpu(self, img_tensor: torch.Tensor, mask: torch.Tensor) -> float:
        """GPU-accelerated color distribution analysis"""
        if len(img_tensor.shape) != 3:
            return 0.5

        # Flatten channels
        inside = img_tensor[mask.unsqueeze(-1).expand_as(img_tensor) > 0].view(-1)
        outside = img_tensor[mask.unsqueeze(-1).expand_as(img_tensor) == 0].view(-1)

        if len(inside) == 0 or len(outside) == 0:
            return 0.5

        # Compare distributions using standard deviation difference
        inside_std = torch.std(inside).item()
        outside_std = torch.std(outside).item()

        std_diff = abs(inside_std - outside_std) / 255.0  # Normalize

        return float(np.clip(std_diff, 0, 1))


# ============================================================================
# FULL PIPELINE: GPU-Accelerated Sequential Ensemble Cascade
# ============================================================================

class SAFEChallengePipelineGPU:
    """
    GPU-accelerated SAFE Challenge pipeline with UniversalFakeDetect.

    4-Class Output:
        0: Natural (real image)
        1: Fully Synthesized (AI-generated)
        2: Locally Edited (copy-move, splicing)
        3: Locally Synthesized (AI in-painting/object insertion)
    """

    def __init__(self, device='cuda', config: Optional[Dict] = None):
        self.device = device

        # Load config
        if config is None:
            config = {
                'global_threshold': 0.0101,  # Optimized UniFake threshold
                'stage2_threshold': 0.3
            }

        self.config = config

        # Initialize stages
        print("Initializing GPU-accelerated SAFE pipeline...")
        print(f"  Stage 1: UniversalFakeDetect (CLIP ViT-L/14) [GPU]")

        self.stage1 = UniversalFakeDetect(
            device=device,
            confidence_threshold=config.get('global_threshold', 0.0101)
        )

        print(f"  Stage 2: GPU Manipulation Localizer (threshold: {config.get('stage2_threshold', 0.3)}) [GPU]")
        self.stage2 = GPUManipulationLocalizer(
            device=device,
            anomaly_threshold=config.get('stage2_threshold', 0.3)
        )

        print(f"  Stage 3: GPU Manipulation Type Analyzer [GPU]")
        self.stage3 = GPUManipulationTypeAnalyzer(device=device)

        print("✓ GPU-accelerated pipeline initialized")

    def predict(self, image_path: str, verbose: bool = False) -> Dict:
        """
        Predict manipulation class for an image.

        Returns:
            {
                'class': int (0-3),
                'confidence': float,
                'stage1_confidence': float,
                'stage2_anomaly': float,
                'reasoning': str
            }
        """
        # Load image
        image = Image.open(image_path).convert('RGB')
        image_np = np.array(image)

        # Stage 1: Global Detection
        if verbose:
            print("Stage 1: Checking for fully synthesized image...")

        is_fake_global, global_conf = self.stage1.predict(image_np)

        if is_fake_global:
            if verbose:
                print(f"✓ Stage 1: Class 1 detected (confidence: {global_conf:.3f})")
            return {
                'class': 1,
                'confidence': global_conf,
                'stage1_confidence': global_conf,
                'stage2_anomaly': 0.0,
                'reasoning': f'Fully synthesized (UniFake confidence: {global_conf:.3f})'
            }

        if verbose:
            print(f"✗ Stage 1: Natural or locally manipulated (confidence: {global_conf:.3f})")

        # Stage 2: Local Manipulation Detection (GPU-accelerated)
        if verbose:
            print("Stage 2: Searching for local manipulations [GPU]...")

        has_local, anomaly_score, anomaly_map = self.stage2.detect_local_anomalies(image_np)

        if not has_local:
            if verbose:
                print(f"✓ Stage 2: Class 0 detected (anomaly: {anomaly_score:.3f})")
            return {
                'class': 0,
                'confidence': 1.0 - anomaly_score,
                'stage1_confidence': global_conf,
                'stage2_anomaly': anomaly_score,
                'reasoning': f'Natural image (anomaly: {anomaly_score:.3f})'
            }

        if verbose:
            print(f"✓ Stage 2: Local manipulation detected (anomaly: {anomaly_score:.3f})")

        # Stage 3: Classify Manipulation Type (GPU-accelerated)
        if verbose:
            print("Stage 3: Classifying manipulation type [GPU]...")

        manip_class = self.stage3.analyze(image_np, anomaly_map)

        if verbose:
            class_name = "Locally Edited" if manip_class == 2 else "Locally Synthesized"
            print(f"✓ Stage 3: Class {manip_class} detected ({class_name})")

        return {
            'class': manip_class,
            'confidence': anomaly_score,
            'stage1_confidence': global_conf,
            'stage2_anomaly': anomaly_score,
            'reasoning': f'Class {manip_class} (anomaly: {anomaly_score:.3f})'
        }


# ============================================================================
# Example Usage
# ============================================================================

if __name__ == "__main__":
    import json

    # Load config
    try:
        with open('config_optimized.json', 'r') as f:
            config = json.load(f)
    except:
        config = {'global_threshold': 0.0101, 'stage2_threshold': 0.3}

    # Initialize pipeline
    pipeline = SAFEChallengePipelineGPU(device='cuda', config=config)

    # Test on an image
    import sys
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        result = pipeline.predict(image_path, verbose=True)
        print(f"\n{'='*60}")
        print(f"Final Result: Class {result['class']} ({result['reasoning']})")
        print(f"{'='*60}")
