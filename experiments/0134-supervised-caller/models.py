"""Low-capacity models for pair ranking and single-choice visibility."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler


def contrast(x):
    return x[...,0,:] - x[...,1,:]


def symmetric(x):
    return np.concatenate([x.mean(axis=-2), abs(contrast(x))],axis=-1)


def transform(x, scale):
    return np.clip(contrast(x)/scale,-3,3)


def rank_fit(x, y):
    # Fitting with both A/B orders and equal weights is equivalent to this
    # no-intercept fit. Columns of y can be independent label permutations.
    scale = np.sqrt(np.mean(contrast(x)**2,axis=0)).clip(1e-8)
    z = transform(x,scale)
    coefs = np.linalg.solve(z.T@z+len(x)*np.eye(z.shape[1]), z.T@y)
    return scale, coefs


def rank_score(x, model):
    scale, coef = model
    return transform(x,scale)@coef


def visible_fit(x, y):
    features = symmetric(x)
    norm = StandardScaler().fit(features)
    clf = LogisticRegression(C=.03,max_iter=1000).fit(norm.transform(features),y)
    return norm.mean_,norm.scale_,clf.coef_[0],clf.intercept_[0]


def visible_score(x, model):
    mean,scale,coef,intercept = model
    return (symmetric(x)-mean)/scale@coef + intercept
