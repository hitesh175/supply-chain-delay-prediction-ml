"""Does anything beyond shipping mode help? Tests extra inputs on the order-grouped holdout.

Run from the repository root: python experiments/feature_test.py
Only inputs known when an order is placed are used. Shipping date, delivery status and
the dataset's own late-risk flag are left out because they reveal the answer.
"""
import sys, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GroupShuffleSplit
raw=pd.read_csv('compressed_data.csv.gz',encoding='latin-1')
d=pd.to_datetime(raw['order date (DateOrders)'])
f=pd.DataFrame({'order':raw['Order Id'],
 'y':raw['Days for shipping (real)']-raw['Days for shipment (scheduled)'],
 'mode':raw['Shipping Mode'],'origin':raw['Customer City'],'dest':raw['Order City'],
 'month':d.dt.month,'weekday':d.dt.weekday,'hour':d.dt.hour,'dom':d.dt.day,
 'market':raw['Market'],'region':raw['Order Region'],'segment':raw['Customer Segment'],
 'category':raw['Category Name'],'dept':raw['Department Name'],'type':raw['Type'],
 'qty':raw['Order Item Quantity'],'value':raw['Sales']})
f['year']=d.dt.year
print('years',f.year.value_counts().to_dict())
cats=['mode','origin','dest','market','region','segment','category','dept','type']
for c in cats: f[c+'_c']=f[c].astype('category').cat.codes
tr,te=next(GroupShuffleSplit(1,test_size=.2,random_state=42).split(f,groups=f.order))
A,B=f.iloc[tr],f.iloc[te]
base=B['mode'].map(A.groupby('mode').y.median())
print('baseline',round(mean_absolute_error(B.y,base),4))
sets={
 'route+mode (current)':['origin_c','dest_c','mode_c'],
 '+calendar':['origin_c','dest_c','mode_c','month','weekday','dom'],
 'mode+calendar':['mode_c','month','weekday','dom'],
 '+market/region':['mode_c','market_c','region_c'],
 '+segment/type':['mode_c','segment_c','type_c'],
 '+product':['mode_c','category_c','dept_c','qty','value'],
 'everything':[c for c in f.columns if c.endswith('_c') ]+['month','weekday','dom','qty','value'],
}
for name,cols in sets.items():
    for mname,m in [('rf',RandomForestRegressor(50,min_samples_leaf=200,random_state=42,n_jobs=-1)),('hgb',HistGradientBoostingRegressor(max_iter=100,learning_rate=.05,random_state=42))]:
        m.fit(A[cols],A.y); p=m.predict(B[cols])
        fl=p>2; late=B.y.values>2
        prec=(fl&late).sum()/max(fl.sum(),1)
        print(f'{name:24s}{mname:4s} mae={mean_absolute_error(B.y,p):.4f} prec={prec:.2f} rec={(fl&late).sum()/late.sum():.2f} flagged={fl.mean():.3f}')
print('--- classifier: late > 2 days')
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
late_tr=(A.y>2).astype(int); late_te=(B.y>2).astype(int).values
rate=A.groupby('mode').apply(lambda g:(g.y>2).mean())
bp=B['mode'].map(rate).values
print(f'mode-rate baseline auc={roc_auc_score(late_te,bp):.3f} ap={average_precision_score(late_te,bp):.3f} base={late_te.mean():.3f}')
for name,cols in sets.items():
    m=HistGradientBoostingClassifier(max_iter=150,learning_rate=.05,min_samples_leaf=200,random_state=42).fit(A[cols],late_tr)
    p=m.predict_proba(B[cols])[:,1]
    k=int(.10*len(p)); top=np.argsort(-p)[:k]
    print(f'{name:24s} auc={roc_auc_score(late_te,p):.3f} ap={average_precision_score(late_te,p):.3f} prec@10%={late_te[top].mean():.2f} rec@10%={late_te[top].sum()/late_te.sum():.2f}')
