from flask import Flask, render_template, request, redirect, url_for
import statistics
import csv
import os

app = Flask(__name__)
CSV_FILE = 'scores.csv'
TEST_QUESTIONS_FILE = 'test_questions.csv'

def read_records():
    records = []
    if os.path.exists(CSV_FILE):
        with open(CSV_FILE, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                records.append({
                    "id": idx,
                    "subject": row['subject'],
                    "book": row['book'],
                    "question_id": row['question_id'],
                    "user": row['user'],
                    "score": float(row['score'])
                })
    return records

def read_test_questions():
    test_questions = []
    if os.path.exists(TEST_QUESTIONS_FILE):
        with open(TEST_QUESTIONS_FILE, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                test_questions.append({
                    "test_id": row['test_id'],
                    "subject": row['subject'],
                    "question_id": row['question_id']
                })
    return test_questions

def write_test_question(test_id, subject, question_id):
    # 既存の関連があるかチェック
    test_questions = read_test_questions()
    for tq in test_questions:
        if tq['test_id'] == test_id and tq['subject'] == subject and tq['question_id'] == question_id:
            return  # 既に存在する場合は何もしない
    
    # 新しい関連を追加
    file_exists = os.path.exists(TEST_QUESTIONS_FILE)
    with open(TEST_QUESTIONS_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['test_id', 'subject', 'question_id'])
        if not file_exists:
            writer.writeheader()
        writer.writerow({
            "test_id": test_id,
            "subject": subject,
            "question_id": question_id
        })

def get_test_ids():
    test_questions = read_test_questions()
    return sorted(set(tq['test_id'] for tq in test_questions if tq['test_id']))

def get_questions_for_test(test_id):
    test_questions = read_test_questions()
    return [tq for tq in test_questions if tq['test_id'] == test_id]

def write_all_records(records):
    with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['subject', 'book', 'question_id', 'user', 'score'])
        writer.writeheader()
        for r in records:
            writer.writerow({
                "subject": r['subject'],
                "book": r['book'],
                "question_id": r['question_id'],
                "user": r['user'],
                "score": r['score']
            })

@app.route('/')
def index():
    records = read_records()
    subject_filter = request.args.get('subject', '')
    book_filter = request.args.get('book', '')
    question_filter = request.args.get('question_id', '')

    filtered_records = [r for r in records if
                        (subject_filter == '' or r['subject'] == subject_filter) and
                        (book_filter == '' or r['book'] == book_filter) and
                        (question_filter == '' or r['question_id'] == question_filter)]

    grouped = {}
    for r in filtered_records:
        key = (r['subject'], r['book'], r['question_id'])
        grouped.setdefault(key, []).append(r)

    results = []
    for (subject, book, qid), recs in grouped.items():
        scores = [r['score'] for r in recs]
        mean = statistics.mean(scores)
        stdev = statistics.pstdev(scores) if len(scores) > 1 else 0
        recs_with_dev = []
        for r in recs:
            deviation = (r['score'] - mean) / stdev * 10 + 50 if stdev != 0 else 50
            recs_with_dev.append({**r, "deviation": round(deviation, 2)})
        results.append({
            "subject": subject,
            "book": book,
            "question_id": qid,
            "mean": round(mean, 2),
            "stdev": round(stdev, 2),
            "records": recs_with_dev
        })

    subjects = sorted(set(r['subject'] for r in records))
    books = sorted(set(r['book'] for r in records))
    questions = sorted(set(r['question_id'] for r in records))

    return render_template('index.html', results=results,
                           subjects=subjects, books=books, questions=questions,
                           selected_subject=subject_filter,
                           selected_book=book_filter,
                           selected_question=question_filter)

@app.route('/add', methods=['POST'])
def add_record():
    records = read_records()
    new_record = {
        "subject": request.form['subject'],
        "book": request.form['book'],
        "question_id": request.form['question_id'],
        "user": request.form['user'],
        "score": float(request.form['score'])
    }
    records.append(new_record)
    write_all_records(records)
    return redirect('/')

@app.route('/edit/<int:record_id>')
def edit_record(record_id):
    records = read_records()
    record = next((r for r in records if r['id'] == record_id), None)
    if record:
        return render_template('edit.html', record=record)
    return "Record not found", 404

@app.route('/update/<int:record_id>', methods=['POST'])
def update_record(record_id):
    records = read_records()
    for r in records:
        if r['id'] == record_id:
            r['subject'] = request.form['subject']
            r['book'] = request.form['book']
            r['question_id'] = request.form['question_id']
            r['user'] = request.form['user']
            r['score'] = float(request.form['score'])
    write_all_records(records)
    return redirect('/')

@app.route('/test', methods=['GET', 'POST'])
def test_mode():
    records = read_records()
    subjects = sorted(set(r['subject'] for r in records))
    selected_subject = request.form.get('subject', '') if request.method == 'POST' else ''
    selected_ids = request.form.getlist('question_ids') if request.method == 'POST' else []
    test_id = request.form.get('test_id', '') if request.method == 'POST' else ''

    if request.method == 'POST' and selected_subject and selected_ids and test_id:
        # テストIDと問題IDの関連をCSVに保存
        for question_id in selected_ids:
            write_test_question(test_id, selected_subject, question_id)
        
        # フィルタしてユーザーごとの合計点を集計
        filtered = [r for r in records if r['subject'] == selected_subject and r['question_id'] in selected_ids]
        user_scores = {}
        for r in filtered:
            user_scores.setdefault(r['user'], 0)
            user_scores[r['user']] += r['score']

        scores_list = list(user_scores.values())
        mean = statistics.mean(scores_list) if scores_list else 0
        stdev = statistics.pstdev(scores_list) if len(scores_list) > 1 else 0

        results = []
        for user, total_score in user_scores.items():
            deviation = (total_score - mean) / stdev * 10 + 50 if stdev != 0 else 50
            results.append({
                "user": user,
                "total_score": total_score,
                "deviation": round(deviation, 2)
            })

        return render_template('test_result.html', test_id=test_id, subject=selected_subject,
                               selected_ids=selected_ids, results=results)

    # GETまたは未選択時
    available_ids = sorted(set(r['question_id'] for r in records if r['subject'] == selected_subject)) if selected_subject else []
    return render_template('test_form.html', subjects=subjects,
                           selected_subject=selected_subject, available_ids=available_ids,
                           selected_ids=selected_ids, test_id=test_id)

@app.route('/comprehensive', methods=['GET', 'POST'])
def comprehensive_mode():
    test_ids = get_test_ids()
    
    selected_test_id = request.form.get('test_id', '') if request.method == 'POST' else ''
    
    if request.method == 'POST' and selected_test_id:
        # 選択されたテストIDに関連する問題を取得
        test_questions = get_questions_for_test(selected_test_id)
        records = read_records()
        
        # テストに関連する記録のみをフィルタ
        filtered_records = []
        for record in records:
            for tq in test_questions:
                if record['subject'] == tq['subject'] and record['question_id'] == tq['question_id']:
                    filtered_records.append(record)
                    break
        
        # ユーザーごと、科目ごとの合計得点を計算
        user_subject_scores = {}
        for r in filtered_records:
            key = (r['user'], r['subject'])
            user_subject_scores.setdefault(key, 0)
            user_subject_scores[key] += r['score']
        
        # 科目別の結果を準備
        subjects = sorted(set(tq['subject'] for tq in test_questions))
        results_by_subject = {}
        user_total_scores = {}  # ユーザーごとの全科目合計点
        
        for subject in subjects:
            subject_scores = {}
            for (user, subj), score in user_subject_scores.items():
                if subj == subject:
                    subject_scores[user] = score
                    # 全科目合計点を計算
                    user_total_scores.setdefault(user, 0)
                    user_total_scores[user] += score
            
            if subject_scores:
                scores_list = list(subject_scores.values())
                mean = statistics.mean(scores_list)
                stdev = statistics.pstdev(scores_list) if len(scores_list) > 1 else 0
                
                user_results = []
                for user, score in subject_scores.items():
                    deviation = 50 + (score - mean) * 10 / stdev if stdev > 0 else 50
                    user_results.append({
                        'user': user,
                        'score': score,
                        'deviation': round(deviation, 2)
                    })
                
                results_by_subject[subject] = {
                    'mean': round(mean, 2),
                    'stdev': round(stdev, 2),
                    'users': sorted(user_results, key=lambda x: x['score'], reverse=True)  # 得点順にソート
                }
        
        # 総合得点の偏差値計算
        total_results = []
        if user_total_scores:
            total_scores_list = list(user_total_scores.values())
            total_mean = statistics.mean(total_scores_list)
            total_stdev = statistics.pstdev(total_scores_list) if len(total_scores_list) > 1 else 0
            
            for user, total_score in user_total_scores.items():
                total_deviation = 50 + (total_score - total_mean) * 10 / total_stdev if total_stdev > 0 else 50
                total_results.append({
                    'user': user,
                    'total_score': total_score,
                    'deviation': round(total_deviation, 2)
                })
            
            total_results = sorted(total_results, key=lambda x: x['total_score'], reverse=True)  # 総合得点順にソート
        
        return render_template('comprehensive_result.html', 
                             test_id=selected_test_id, 
                             results_by_subject=results_by_subject,
                             total_results=total_results,
                             total_mean=round(total_mean, 2) if user_total_scores else 0,
                             total_stdev=round(total_stdev, 2) if user_total_scores else 0)
    
    return render_template('comprehensive_form.html', test_ids=test_ids, selected_test_id=selected_test_id)

@app.route('/ranking', methods=['GET', 'POST'])
def ranking_mode():
    records = read_records()
    subjects = sorted(set(r['subject'] for r in records))
    books = sorted(set(r['book'] for r in records))
    
    selected_subject = request.form.get('subject', '') if request.method == 'POST' else ''
    selected_book = request.form.get('book', '') if request.method == 'POST' else ''
    selected_question = request.form.get('question_id', '') if request.method == 'POST' else ''
    sort_by = request.form.get('sort_by', 'score') if request.method == 'POST' else 'score'
    
    if request.method == 'POST':
        # フィルタリング
        filtered_records = []
        for r in records:
            # 全ての条件をチェック（空文字列の場合は条件なし）
            if (not selected_subject or r['subject'] == selected_subject) and \
               (not selected_book or r['book'] == selected_book) and \
               (not selected_question or r['question_id'] == selected_question):
                filtered_records.append(r)
        
        # ソート
        if sort_by == 'score':
            sorted_records = sorted(filtered_records, key=lambda x: x['score'], reverse=True)
        elif sort_by == 'book':
            sorted_records = sorted(filtered_records, key=lambda x: (x['book'], -x['score']))
        elif sort_by == 'question_id':
            sorted_records = sorted(filtered_records, key=lambda x: (x['question_id'], -x['score']))
        elif sort_by == 'subject':
            sorted_records = sorted(filtered_records, key=lambda x: (x['subject'], -x['score']))
        else:
            sorted_records = sorted(filtered_records, key=lambda x: x['score'], reverse=True)
        
        # 偏差値計算
        if sorted_records:
            scores = [r['score'] for r in sorted_records]
            mean = statistics.mean(scores)
            stdev = statistics.pstdev(scores) if len(scores) > 1 else 0
            
            ranking_results = []
            for i, r in enumerate(sorted_records):
                deviation = 50 + (r['score'] - mean) * 10 / stdev if stdev > 0 else 50
                ranking_results.append({
                    'rank': i + 1,
                    'user': r['user'],
                    'subject': r['subject'],
                    'book': r['book'],
                    'question_id': r['question_id'],
                    'score': r['score'],
                    'deviation': round(deviation, 2)
                })
            
            return render_template('ranking_result.html', 
                                 results=ranking_results,
                                 selected_subject=selected_subject,
                                 selected_book=selected_book,
                                 selected_question=selected_question,
                                 sort_by=sort_by,
                                 mean=round(mean, 2),
                                 stdev=round(stdev, 2))
    
    # 選択された条件に基づいて利用可能な選択肢を取得
    available_books = sorted(set(r['book'] for r in records 
                               if not selected_subject or r['subject'] == selected_subject))
    available_questions = sorted(set(r['question_id'] for r in records 
                                   if (not selected_subject or r['subject'] == selected_subject) and 
                                   (not selected_book or r['book'] == selected_book)))
    
    return render_template('ranking_form.html', 
                         subjects=subjects,
                         books=books,
                         available_books=available_books,
                         available_questions=available_questions,
                         selected_subject=selected_subject,
                         selected_book=selected_book,
                         selected_question=selected_question,
                         sort_by=sort_by)

if __name__ == '__main__':
    # app.run(debug=True)
    app.run(host='0.0.0.0', port=5002, debug=True)
