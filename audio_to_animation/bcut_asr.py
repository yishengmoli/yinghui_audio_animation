import json
import time
import logging
import requests
from typing import Optional, List, Dict, Any
from pathlib import Path

API_BASE_URL = "https://member.bilibili.com/x/bcut/rubick-interface"
API_REQ_UPLOAD = API_BASE_URL + "/resource/create"
API_COMMIT_UPLOAD = API_BASE_URL + "/resource/create/complete"
API_CREATE_TASK = API_BASE_URL + "/task"
API_QUERY_RESULT = API_BASE_URL + "/task/result"


class BcutASRResult:
    def __init__(self, text: str, start_time: float, end_time: float):
        self.text = text
        self.start_time = start_time
        self.end_time = end_time


class BcutASR:
    headers = {
        'User-Agent': 'Bilibili/1.0.0 (https://www.bilibili.com)',
        'Content-Type': 'application/json'
    }

    def __init__(self):
        self.session = requests.Session()
        self.task_id: Optional[str] = None
        self._in_boss_key: Optional[str] = None
        self._resource_id: Optional[str] = None
        self._upload_id: Optional[str] = None
        self._upload_urls: List[str] = []
        self._per_size: Optional[int] = None
        self._clips: Optional[int] = None
        self._etags: List[str] = []
        self._download_url: Optional[str] = None
        self._file_binary: Optional[bytes] = None

    def load_audio(self, audio_path: str) -> bool:
        try:
            with open(audio_path, 'rb') as f:
                self._file_binary = f.read()
            return True
        except Exception as e:
            return False

    def load_audio_bytes(self, audio_bytes: bytes) -> bool:
        self._file_binary = audio_bytes
        return True

    def _upload(self) -> None:
        if not self._file_binary:
            raise ValueError("No audio data loaded")
        
        payload = json.dumps({
            "type": 2,
            "name": "audio.mp3",
            "size": len(self._file_binary),
            "ResourceFileType": "mp3",
            "model_id": "8",
        })

        resp = requests.post(API_REQ_UPLOAD, data=payload, headers=self.headers)
        resp.raise_for_status()
        resp = resp.json()
        resp_data = resp["data"]

        self._in_boss_key = resp_data["in_boss_key"]
        self._resource_id = resp_data["resource_id"]
        self._upload_id = resp_data["upload_id"]
        self._upload_urls = resp_data["upload_urls"]
        self._per_size = resp_data["per_size"]
        self._clips = len(resp_data["upload_urls"])

        self._upload_part()
        self._commit_upload()

    def _upload_part(self) -> None:
        for clip in range(self._clips):
            start_range = clip * self._per_size
            end_range = (clip + 1) * self._per_size
            resp = requests.put(
                self._upload_urls[clip],
                data=self._file_binary[start_range:end_range],
                headers=self.headers
            )
            resp.raise_for_status()
            etag = resp.headers.get("Etag")
            self._etags.append(etag)

    def _commit_upload(self) -> None:
        data = json.dumps({
            "InBossKey": self._in_boss_key,
            "ResourceId": self._resource_id,
            "Etags": ",".join(self._etags),
            "UploadId": self._upload_id,
            "model_id": "8",
        })
        resp = requests.post(API_COMMIT_UPLOAD, data=data, headers=self.headers)
        resp.raise_for_status()
        resp = resp.json()
        self._download_url = resp["data"]["download_url"]

    def _create_task(self) -> str:
        resp = requests.post(
            API_CREATE_TASK, 
            json={"resource": self._download_url, "model_id": "8"}, 
            headers=self.headers
        )
        resp.raise_for_status()
        resp = resp.json()
        self.task_id = resp["data"]["task_id"]
        return self.task_id

    def _query_result(self, task_id: Optional[str] = None) -> Dict:
        resp = requests.get(
            API_QUERY_RESULT, 
            params={"model_id": 7, "task_id": task_id or self.task_id}, 
            headers=self.headers
        )
        resp.raise_for_status()
        resp = resp.json()
        return resp["data"]

    def recognize(self, audio_path: str = None, audio_bytes: bytes = None, callback=None) -> List[BcutASRResult]:
        if audio_path:
            if not self.load_audio(audio_path):
                return []
        elif audio_bytes:
            self.load_audio_bytes(audio_bytes)
        else:
            raise ValueError("No audio provided")

        if callback:
            callback(10, "Uploading audio...")
        
        self._upload()
        
        if callback:
            callback(50, "Creating task...")
        self._create_task()
        
        if callback:
            callback(60, "Processing...")
        
        for i in range(500):
            task_resp = self._query_result()
            if task_resp["state"] == 4:
                break
            if callback and i % 5 == 0:
                progress = 60 + int(i / 500 * 35)
                callback(progress, "Processing...")
            time.sleep(1)
        
        if callback:
            callback(100, "Done")
        
        return self._parse_results(task_resp)
    
    def _parse_results(self, task_resp: dict) -> List[BcutASRResult]:
        result_data = json.loads(task_resp["result"])
        
        results = []
        for u in result_data.get('utterances', []):
            # BcutASR returns time in milliseconds, convert to seconds
            results.append(BcutASRResult(
                text=u['transcript'],
                start_time=u['start_time'] / 1000.0,
                end_time=u['end_time'] / 1000.0
            ))
        
        return results
    
    def get_text(self, results: List[BcutASRResult]) -> str:
        return ''.join([r.text for r in results])
    
    def get_words_with_timestamps(self, results: List[BcutASRResult]) -> List[Dict]:
        words = []
        for result in results:
            words.append({
                'word': result.text,
                'start': result.start_time,
                'end': result.end_time,
                'conf': 1.0
            })
        return words
    
    def get_chars_with_timestamps(self, task_resp: dict) -> List[Dict]:
        """Extract character-level timestamps from BcutASR result."""
        result_data = json.loads(task_resp["result"])
        chars = []
        
        for u in result_data.get('utterances', []):
            word_list = u.get('words', [])
            for w in word_list:
                label = w.get('label', '')
                start_time = w.get('start_time', 0)
                end_time = w.get('end_time', 0)
                
                if not label.strip():
                    continue
                
                if len(label) > 1:
                    char_count = len(label)
                    duration = end_time - start_time
                    char_duration = duration / char_count if char_count > 0 else 0
                    
                    for i, char in enumerate(label):
                        if not char.strip():
                            continue
                        chars.append({
                            'char': char,
                            'start': (start_time + i * char_duration) / 1000.0,
                            'end': (start_time + (i + 1) * char_duration) / 1000.0,
                            'conf': 1.0
                        })
                else:
                    chars.append({
                        'char': label,
                        'start': start_time / 1000.0,
                        'end': end_time / 1000.0,
                        'conf': 1.0
                    })
        
        return chars
