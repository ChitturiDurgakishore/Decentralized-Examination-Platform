import os
import tempfile
from storage.ipfs_service import IPFSService
from storage.encryption_service import EncryptionService
from .models import QuestionPaper


class QuestionPaperService:

    @staticmethod
    def upload_question_paper(exam, uploaded_file):
        """
        Full pipeline:
        upload -> encrypt -> ipfs -> save db
        """

        ipfs = IPFSService()

        # create temp files
        with tempfile.NamedTemporaryFile(delete=False) as temp_input:
            for chunk in uploaded_file.chunks():
                temp_input.write(chunk)
            temp_input_path = temp_input.name

        encrypted_path = temp_input_path + "_enc"

        # generate encryption key
        key = EncryptionService.generate_key()

        # encrypt file
        EncryptionService.encrypt_file(
            temp_input_path,
            encrypted_path,
            key
        )

        # upload to IPFS
        cid = ipfs.upload_file(encrypted_path)

        # save in DB
        paper = QuestionPaper.objects.create(
            exam=exam,
            ipfs_cid=cid,
            encryption_key=key.decode(),
            is_released=False
        )

        # cleanup temp files
        os.remove(temp_input_path)
        os.remove(encrypted_path)

        return paper


from datetime import datetime
from django.utils import timezone


class ExamAccessService:

    @staticmethod
    def is_exam_live(exam):
        now = timezone.localtime()

        exam_start = datetime.combine(exam.exam_date, exam.start_time)
        exam_end = datetime.combine(exam.exam_date, exam.end_time)

        exam_start = timezone.make_aware(exam_start)
        exam_end = timezone.make_aware(exam_end)

        return exam_start <= now <= exam_end
