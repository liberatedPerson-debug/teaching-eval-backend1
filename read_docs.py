from docx import Document

def read_docx(file_path):
    doc = Document(file_path)
    full_text = []
    for para in doc.paragraphs:
        full_text.append(para.text)
    return '\n'.join(full_text)

# Read Appendix 10
appendix10_path = r'D:\7020250506\计算机基础数学\teaching-eval-backend\text\附录10：高校教师教学质量评价.docx'
appendix10_content = read_docx(appendix10_path)
print("附录10内容：")
print(appendix10_content)
print("\n" + "="*50 + "\n")

# Read Appendix 17
appendix17_path = r'D:\7020250506\计算机基础数学\teaching-eval-backend\text\附录17：马尔科夫链项目评价标准.docx'
appendix17_content = read_docx(appendix17_path)
print("附录17内容：")
print(appendix17_content)